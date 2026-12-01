"""Small-file checks for the separate new-PC data/model setup path."""

import hashlib
import json
import tarfile
from pathlib import Path
from types import SimpleNamespace

import huggingface_hub
import pytest

from scripts import bootstrap_new_pc as bootstrap


def test_default_setup_does_not_require_or_download_8b(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["bootstrap_new_pc", "--check-only"])
    monkeypatch.setattr(bootstrap, "verify_dataset", lambda: True)
    monkeypatch.setattr(bootstrap, "verify_ranker", lambda: True)

    def forbidden(*_args):
        pytest.fail("Ollama setup must not read or download the Transformers model")

    monkeypatch.setattr(bootstrap, "pinned_qwen", forbidden)
    bootstrap.main()
    output = capsys.readouterr().out
    assert "backend=ollama" in output
    assert "final_dataset=True" in output


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_dataset(root: Path) -> Path:
    directory = root / "data/processed/course_cascade" / bootstrap.EXPECTED_DATA_VERSION
    directory.mkdir(parents=True)
    names = (
        "movie_catalog.parquet",
        "train.parquet",
        "train_feature_events.parquet",
        "movie_availability.parquet",
    )
    for name in names:
        (directory / name).write_bytes(name.encode())
    (directory / "serving_manifest.json").write_text(
        json.dumps({"files": {name: _sha(directory / name) for name in names}}), encoding="utf-8"
    )
    (directory / "manifest.json").write_text("{}", encoding="utf-8")
    pointer = directory.parent / "current.json"
    pointer.write_text(
        json.dumps(
            {
                "path": f"data/processed/course_cascade/{bootstrap.EXPECTED_DATA_VERSION}",
                "manifest_sha256": _sha(directory / "manifest.json"),
            }
        ),
        encoding="utf-8",
    )
    return directory.parent


def test_dataset_manifest_and_staged_install(tmp_path, monkeypatch):
    source_root = tmp_path / "source"
    dataset = _write_dataset(source_root)
    pinned = json.loads(
        (dataset / bootstrap.EXPECTED_DATA_VERSION / "serving_manifest.json").read_text()
    )
    pinned["source_catalog_manifest_sha256"] = _sha(
        dataset / bootstrap.EXPECTED_DATA_VERSION / "manifest.json"
    )
    monkeypatch.setattr(bootstrap, "pinned_serving", lambda: pinned)
    assert bootstrap.verify_dataset(source_root)
    archive_path = tmp_path / "dataset.tar"
    with tarfile.open(archive_path, "w") as archive:
        for path in dataset.rglob("*"):
            if path.is_file():
                archive.add(path, arcname=path.relative_to(source_root).as_posix())

    target_root = tmp_path / "target"
    target_root.mkdir()
    monkeypatch.setattr(bootstrap, "ROOT", target_root)
    monkeypatch.setattr(bootstrap, "DATA_DIRECTORY", target_root / "data/processed/course_cascade")
    monkeypatch.setattr(bootstrap, "download_asset", lambda *_args: archive_path)
    bootstrap.install_dataset({bootstrap.DATA_ARCHIVE: {}}, {bootstrap.DATA_ARCHIVE: "x"}, tmp_path)
    assert bootstrap.verify_dataset()
    (bootstrap.DATA_DIRECTORY / bootstrap.EXPECTED_DATA_VERSION / "train.parquet").write_bytes(
        b"wrong"
    )
    assert not bootstrap.verify_dataset()


def test_self_consistent_modified_dataset_is_rejected(tmp_path, monkeypatch):
    dataset = _write_dataset(tmp_path)
    directory = dataset / bootstrap.EXPECTED_DATA_VERSION
    pinned = json.loads((directory / "serving_manifest.json").read_text())
    pinned["source_catalog_manifest_sha256"] = _sha(directory / "manifest.json")
    monkeypatch.setattr(bootstrap, "pinned_serving", lambda: pinned)
    assert bootstrap.verify_dataset(tmp_path)
    (directory / "train.parquet").write_bytes(b"replaced")
    changed = json.loads((directory / "serving_manifest.json").read_text())
    changed["files"]["train.parquet"] = _sha(directory / "train.parquet")
    (directory / "serving_manifest.json").write_text(json.dumps(changed))
    assert not bootstrap.verify_dataset(tmp_path)


def test_existing_verified_qwen_is_reused(tmp_path, monkeypatch):
    source = tmp_path / "existing"
    source.mkdir()
    (source / "config.json").write_bytes(b"pinned")
    target = tmp_path / "project/model"
    monkeypatch.setattr(bootstrap, "ROOT", tmp_path)
    monkeypatch.setattr(bootstrap, "MODEL_DIRECTORY", target)
    expected = _sha(source / "config.json")
    monkeypatch.setattr(bootstrap, "pinned_qwen", lambda: ("revision", {"config.json": expected}))
    monkeypatch.setattr(bootstrap, "existing_qwen_candidates", lambda _path, _rev: [source])
    bootstrap.install_qwen()
    assert (target / "config.json").read_bytes() == b"pinned"


def test_missing_qwen_uses_pinned_hugging_face_revision(tmp_path, monkeypatch):
    target = tmp_path / "project/model"
    expected = hashlib.sha256(b"pinned").hexdigest()
    seen = {}

    def fake_snapshot_download(**kwargs):
        seen.update(kwargs)
        target.mkdir(parents=True, exist_ok=True)
        (target / "config.json").write_bytes(b"pinned")

    monkeypatch.setattr(bootstrap, "ROOT", tmp_path)
    monkeypatch.setattr(bootstrap, "MODEL_DIRECTORY", target)
    monkeypatch.setattr(
        bootstrap, "pinned_qwen", lambda: ("fixed-revision", {"config.json": expected})
    )
    monkeypatch.setattr(bootstrap, "existing_qwen_candidates", lambda _path, _rev: [])
    monkeypatch.setattr(huggingface_hub, "snapshot_download", fake_snapshot_download)
    monkeypatch.setattr(
        bootstrap.shutil, "disk_usage", lambda _path: SimpleNamespace(free=40_000_000_000)
    )
    bootstrap.install_qwen()
    assert seen["repo_id"] == "Qwen/Qwen3-8B"
    assert seen["revision"] == "fixed-revision"
    assert bootstrap.invalid_qwen_files(target, {"config.json": expected}) == []
