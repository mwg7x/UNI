"""Verify and restore the complete local bundle from GitHub Release files."""

from __future__ import annotations

import argparse
import hashlib
import tarfile
from pathlib import Path

CORE = "MovieRecommender_Friend_core.tar"
BUFFER_BYTES = 8 * 1024 * 1024


def digest_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(BUFFER_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def assemble(parts_dir: Path) -> Path:
    checksums_path = parts_dir / "SHA256SUMS.txt"
    if not checksums_path.is_file():
        raise FileNotFoundError(f"Download {checksums_path.name} into {parts_dir}")
    checksums = dict(
        line.strip().split("  ", 1)[::-1]
        for line in checksums_path.read_text(encoding="ascii").splitlines()
        if line.strip()
    )
    if CORE not in checksums:
        raise ValueError("The release checksum list is incomplete")
    core_path = parts_dir / CORE
    if not core_path.is_file() or digest_file(core_path) != checksums[CORE]:
        raise ValueError(f"Missing or incorrect {CORE}")

    shards = sorted(name for name in checksums if name.endswith(".safetensors"))
    if len(shards) != 5:
        raise ValueError("The release must include all five Qwen model shards")
    for shard in shards:
        names = sorted(name for name in checksums if name.startswith(shard + ".part"))
        if not names or names != [f"{shard}.part{i:02d}" for i in range(1, len(names) + 1)]:
            raise ValueError(f"Incomplete numbered parts for {shard}")
        for name in names:
            part = parts_dir / name
            if not part.is_file() or digest_file(part) != checksums[name]:
                raise ValueError(f"Missing or incorrect {name}")
            print(f"Verified {name}", flush=True)

    destination = parts_dir / "MovieRecommender_Friend"
    if destination.exists():
        raise FileExistsError(f"Move the existing {destination} before restoring")
    with tarfile.open(core_path, "r") as archive:
        for member in archive.getmembers():
            path = Path(member.name)
            if (
                path.is_absolute()
                or ".." in path.parts
                or path.parts[0] != destination.name
                or not member.isfile()
            ):
                raise ValueError(f"Unsafe archive entry: {member.name}")
        archive.extractall(parts_dir)

    model_dir = destination / "models" / "base" / "Qwen3-8B"
    model_dir.mkdir(parents=True, exist_ok=True)
    for shard in shards:
        target = model_dir / shard
        digest = hashlib.sha256()
        try:
            with target.open("wb") as output:
                for name in sorted(name for name in checksums if name.startswith(shard + ".part")):
                    with (parts_dir / name).open("rb") as source:
                        for chunk in iter(lambda: source.read(BUFFER_BYTES), b""):
                            output.write(chunk)
                            digest.update(chunk)
            if digest.hexdigest() != checksums[shard]:
                raise ValueError(f"Full model checksum mismatch: {shard}")
        except Exception:
            target.unlink(missing_ok=True)
            raise
        print(f"Restored {shard}", flush=True)
    print(f"Complete local project: {destination}")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parts_dir", type=Path, help="Folder containing all release downloads")
    assemble(parser.parse_args().parts_dir)
