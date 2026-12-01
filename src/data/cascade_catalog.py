"""Resolve and verify the self-contained cascade serving bundle."""

import json

from src.common.config import ROOT, project_path
from src.common.io import sha256_file

POINTER = ROOT / "data/processed/course_cascade/current.json"
REQUIRED = (
    "movie_catalog.parquet",
    "train.parquet",
    "train_feature_events.parquet",
    "movie_availability.parquet",
)


def pinned_serving():
    """Anchor dataset verification to the receipt shipped with source, not downloaded data."""
    return json.loads(
        (ROOT / "reports/evidence/cascade_serving_manifest.json").read_text(encoding="utf-8")
    )


def serving_bundle():
    pointer = json.loads(POINTER.read_text(encoding="utf-8"))
    directory = project_path(pointer["path"])
    if not directory.is_relative_to(POINTER.parent) or directory == POINTER.parent:
        raise ValueError("Unexpected cascade bundle path")
    manifest = json.loads((directory / "serving_manifest.json").read_text(encoding="utf-8"))
    pinned = pinned_serving()
    expected_manifest = pinned["source_catalog_manifest_sha256"]
    if (
        pointer["manifest_sha256"] != expected_manifest
        or sha256_file(directory / "manifest.json") != expected_manifest
        or manifest["files"] != pinned["files"]
    ):
        raise ValueError("Cascade bundle differs from the source-pinned serving receipt")
    if manifest["status"] != "PASSED" or set(manifest["files"]) != set(REQUIRED):
        raise ValueError("Incomplete cascade serving manifest")
    for name in REQUIRED:
        if sha256_file(directory / name) != manifest["files"][name]:
            raise ValueError(f"Cascade serving file changed: {name}")
    return directory


def catalog_path(mode="full"):
    if mode != "full":
        raise ValueError("The retained cascade bundle is full-catalog only")
    return serving_bundle() / "movie_catalog.parquet"
