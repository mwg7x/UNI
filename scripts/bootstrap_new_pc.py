"""Install verified data, ranker, and pinned Qwen files into a source clone.

Run this from the new PC's UNI Python environment after installing the project
dependencies. It never performs inference or changes an existing environment.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import shutil
import tarfile
import tempfile
from pathlib import Path

import yaml

from scripts.assemble_release import digest_file
from scripts.download_full_release import download_asset, parse_checksums, release_assets
from src.data.cascade_catalog import pinned_serving

ROOT = Path(__file__).resolve().parents[1]
DATA_RELEASE_TAG = "final-dataset-2026-11-30"
DATA_ARCHIVE = "MovieRecommender_Final_Dataset.tar"
DATA_ARCHIVE_SHA256 = "739f03b25057ee4fafdf48cf3345677ac3442d1c3580003055830ea6dc51d487"
DATA_DIRECTORY = ROOT / "data/processed/course_cascade"
EXPECTED_DATA_VERSION = "d9a9e30261317b95"
MODEL_DIRECTORY = ROOT / "models/base/Qwen3-8B"
QWEN_REPO = "Qwen/Qwen3-8B"
MODEL_OPTIONAL_FILES = {
    "generation_config.json",
    "vocab.json",
    "merges.txt",
    "LICENSE",
    "README.md",
}


def pinned_qwen() -> tuple[str, dict[str, str]]:
    tree = ast.parse((ROOT / "src/llm/local_qwen.py").read_text(encoding="utf-8"))
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in {"REVISION", "MODEL_HASHES"}:
                values[target.id] = ast.literal_eval(node.value)
    return values["REVISION"], values["MODEL_HASHES"]


def ranker_config() -> dict:
    return yaml.safe_load((ROOT / "configs/all_ratings_ranker.yaml").read_text(encoding="utf-8"))


def project_path(base: Path, relative: str) -> Path:
    path = (base / relative).resolve()
    if not path.is_relative_to(base.resolve()):
        raise ValueError(f"Path leaves the project: {relative}")
    return path


def verify_dataset(base: Path | None = None) -> bool:
    base = ROOT if base is None else base
    pointer = base / "data/processed/course_cascade/current.json"
    if not pointer.is_file():
        return False
    try:
        selected = json.loads(pointer.read_text(encoding="utf-8"))
        version = project_path(base, selected["path"])
        if version.name != EXPECTED_DATA_VERSION:
            return False
        if digest_file(version / "manifest.json") != selected["manifest_sha256"]:
            return False
        serving = json.loads((version / "serving_manifest.json").read_text(encoding="utf-8"))
        pinned = pinned_serving()
        if (
            selected["manifest_sha256"] != pinned["source_catalog_manifest_sha256"]
            or serving["files"] != pinned["files"]
        ):
            return False
        required = {
            "movie_catalog.parquet",
            "train.parquet",
            "train_feature_events.parquet",
            "movie_availability.parquet",
        }
        if set(serving["files"]) != required:
            return False
        return all(digest_file(version / name) == serving["files"][name] for name in required)
    except (OSError, KeyError, ValueError, json.JSONDecodeError):
        return False


def verify_ranker() -> bool:
    config = ranker_config()
    for path_key, hash_key in (
        ("model_path", "model_sha256"),
        ("selection_path", "selection_sha256"),
        ("test_path", "test_sha256"),
    ):
        path = project_path(ROOT, config[path_key])
        if not path.is_file() or digest_file(path) != config[hash_key]:
            return False
    return True


def invalid_qwen_files(directory: Path, hashes: dict[str, str]) -> list[str]:
    return [
        name
        for name, expected in hashes.items()
        if not (directory / name).is_file() or digest_file(directory / name) != expected
    ]


def dataset_assets() -> tuple[dict[str, dict], dict[str, str], Path]:
    assets = {asset["name"]: asset for asset in release_assets(DATA_RELEASE_TAG)}
    required = {DATA_ARCHIVE, "SHA256SUMS.txt", ranker_config()["model_path"].split("/")[-1]}
    if not required.issubset(assets):
        raise ValueError("The final-data Release is missing the dataset or ranker")
    downloads = ROOT / ".cache/new_pc_downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    checksum_path = download_asset(assets["SHA256SUMS.txt"], downloads, None)
    checksums = parse_checksums(checksum_path)
    if DATA_ARCHIVE not in checksums:
        raise ValueError("The dataset checksum is missing")
    if checksums[DATA_ARCHIVE] != DATA_ARCHIVE_SHA256:
        raise ValueError("Dataset release checksum differs from the source-pinned archive")
    return assets, checksums, downloads


def install_dataset(assets: dict[str, dict], checksums: dict[str, str], downloads: Path) -> None:
    if verify_dataset():
        print("Final dataset already verified; reusing it", flush=True)
        return
    if DATA_DIRECTORY.exists():
        raise RuntimeError(f"Existing dataset failed verification: {DATA_DIRECTORY}")
    archive_path = download_asset(assets[DATA_ARCHIVE], downloads, checksums[DATA_ARCHIVE])
    staging_parent = ROOT / ".cache"
    staging_parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="dataset-", dir=staging_parent) as temporary:
        staging = Path(temporary)
        with tarfile.open(archive_path, "r") as archive:
            for member in archive.getmembers():
                path = Path(member.name)
                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or path.parts[:3] != ("data", "processed", "course_cascade")
                    or not member.isfile()
                ):
                    raise ValueError(f"Unsafe dataset archive entry: {member.name}")
            archive.extractall(staging)
        if not verify_dataset(staging):
            raise ValueError("Downloaded final dataset failed its serving manifest checks")
        source = staging / "data/processed/course_cascade"
        DATA_DIRECTORY.parent.mkdir(parents=True, exist_ok=True)
        if DATA_DIRECTORY.exists():
            raise RuntimeError("Dataset appeared while installing; refusing to overwrite it")
        os.replace(source, DATA_DIRECTORY)
    if not verify_dataset():
        raise ValueError("Installed final dataset failed verification")
    print("Downloaded and verified final dataset from GitHub", flush=True)


def install_ranker(assets: dict[str, dict], downloads: Path) -> None:
    if verify_ranker():
        print("Selected LightGBM ranker already verified; reusing it", flush=True)
        return
    config = ranker_config()
    target = project_path(ROOT, config["model_path"])
    if target.exists():
        raise RuntimeError(f"Existing ranker failed verification: {target}")
    asset = assets[target.name]
    downloaded = download_asset(asset, downloads, config["model_sha256"])
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(downloaded, target)
    if not verify_ranker():
        target.unlink(missing_ok=True)
        raise ValueError("Downloaded ranker failed pinned verification")
    print("Downloaded and verified selected LightGBM ranker from GitHub", flush=True)


def existing_qwen_candidates(explicit: Path | None, revision: str) -> list[Path]:
    candidates = []
    if explicit is not None:
        candidates.append(explicit)
    configured = os.environ.get("QWEN3_8B_PATH")
    if configured:
        candidates.append(Path(configured))
    home = Path.home()
    candidates.extend(
        [
            home / "Documents/MovieRecommender/models/base/Qwen3-8B",
            home / "Documents/MovieRecommender_Friend/models/base/Qwen3-8B",
            home
            / "Downloads/MovieRecommender_GitHub_Bundle"
            / "MovieRecommender_Friend/models/base/Qwen3-8B",
        ]
    )
    cache_root = Path(os.environ.get("HUGGINGFACE_HUB_CACHE", home / ".cache/huggingface/hub"))
    candidates.append(cache_root / f"models--Qwen--Qwen3-8B/snapshots/{revision}")
    if os.environ.get("HF_HOME"):
        candidates.append(
            Path(os.environ["HF_HOME"]) / f"hub/models--Qwen--Qwen3-8B/snapshots/{revision}"
        )
    return [candidate.resolve() for candidate in candidates if candidate.is_dir()]


def install_qwen(explicit: Path | None = None) -> None:
    revision, hashes = pinned_qwen()
    if not invalid_qwen_files(MODEL_DIRECTORY, hashes):
        print("Pinned Qwen3-8B already verified in the project; reusing it", flush=True)
        return
    for source in existing_qwen_candidates(explicit, revision):
        if source == MODEL_DIRECTORY.resolve():
            continue
        if invalid_qwen_files(source, hashes):
            if explicit is not None and source == explicit.resolve():
                raise ValueError(f"The specified Qwen folder is not the pinned model: {source}")
            continue
        missing = invalid_qwen_files(MODEL_DIRECTORY, hashes)
        required_bytes = sum((source / name).stat().st_size for name in missing)
        if shutil.disk_usage(ROOT).free < required_bytes + 1_000_000_000:
            raise OSError("Not enough free space to copy the verified Qwen model")
        MODEL_DIRECTORY.mkdir(parents=True, exist_ok=True)
        for path in source.iterdir():
            if path.is_file():
                shutil.copy2(path, MODEL_DIRECTORY / path.name)
        if invalid_qwen_files(MODEL_DIRECTORY, hashes):
            raise ValueError("Copied Qwen model failed pinned verification")
        print(f"Reused verified Qwen3-8B from {source}", flush=True)
        return

    from huggingface_hub import snapshot_download

    required = sorted(set(hashes) | MODEL_OPTIONAL_FILES)
    if shutil.disk_usage(ROOT).free < 17_000_000_000:
        raise OSError("Need at least 17 GB free to download the pinned Qwen model")
    MODEL_DIRECTORY.mkdir(parents=True, exist_ok=True)
    print(f"Downloading pinned {QWEN_REPO} revision {revision} from Hugging Face", flush=True)
    snapshot_download(
        repo_id=QWEN_REPO,
        revision=revision,
        local_dir=MODEL_DIRECTORY,
        allow_patterns=required,
        max_workers=2,
    )
    invalid = invalid_qwen_files(MODEL_DIRECTORY, hashes)
    if invalid:
        raise ValueError(f"Downloaded Qwen snapshot failed verification: {invalid}")
    print("Downloaded and verified pinned Qwen3-8B from Hugging Face", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--qwen-path", type=Path, help="Existing Qwen3-8B folder to verify before downloading"
    )
    parser.add_argument("--check-only", action="store_true", help="Verify without downloading")
    parser.add_argument(
        "--backend",
        choices=("ollama", "local_qwen"),
        default="ollama",
        help="Ollama uses its own installed model; local_qwen restores the legacy 8B snapshot",
    )
    args = parser.parse_args()
    backend = args.backend
    revision, hashes = pinned_qwen() if backend == "local_qwen" else (None, {})
    print(f"backend={backend}")
    if args.check_only:
        data_ready = verify_dataset()
        ranker_ready = verify_ranker()
        qwen_ready = backend == "ollama" or not invalid_qwen_files(MODEL_DIRECTORY, hashes)
        print(f"final_dataset={data_ready}")
        print(f"ranker={ranker_ready}")
        if backend == "local_qwen":
            print(f"qwen_revision={revision}")
            print(f"qwen_verified={qwen_ready}")
        else:
            print("Ollama model is managed separately; the launcher checks it before starting.")
        if not (data_ready and ranker_ready and qwen_ready):
            raise SystemExit(1)
        return
    if not (verify_dataset() and verify_ranker()):
        assets, checksums, downloads = dataset_assets()
        install_dataset(assets, checksums, downloads)
        install_ranker(assets, downloads)
    if backend == "local_qwen":
        install_qwen(args.qwen_path)
    ready = verify_dataset() and verify_ranker()
    if backend == "local_qwen":
        ready = ready and not invalid_qwen_files(MODEL_DIRECTORY, hashes)
    if not ready:
        raise RuntimeError("One or more runtime assets failed final verification")
    print("All runtime data and model files are verified. The app can be started locally.")
    if backend == "ollama":
        print("Next: ollama pull qwen3:4b, then run Run-Ollama.ps1.")


if __name__ == "__main__":
    main()
