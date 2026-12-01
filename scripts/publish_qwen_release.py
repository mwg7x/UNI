"""Transfer the pinned, publicly licensed Qwen weights to a GitHub Release.

Run only from the manually dispatched GitHub Actions workflow. No model runs in
the workflow; it copies bytes from the pinned Hugging Face revision, checks
their hashes, and splits them below GitHub's release asset size limit.
"""

from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "Mos3ad10/UNI"
TAG = "full-local-bundle-2026-11-29"
PART_BYTES = 1_900_000_000
BUFFER_BYTES = 8 * 1024 * 1024


def pinned_model() -> tuple[str, dict[str, str]]:
    tree = ast.parse((ROOT / "src/llm/local_qwen.py").read_text(encoding="utf-8"))
    constants = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in {"REVISION", "MODEL_HASHES"}:
                constants[target.id] = ast.literal_eval(node.value)
    return constants["REVISION"], constants["MODEL_HASHES"]


def gh(*args: str) -> None:
    subprocess.run(["gh", *args, "--repo", REPO], check=True)


def download_model(name: str, revision: str, target: Path, expected: str) -> None:
    url = f"https://huggingface.co/Qwen/Qwen3-8B/resolve/{revision}/{name}"
    for attempt in range(1, 4):
        digest = hashlib.sha256()
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "UNI-release-transfer"})
            with urllib.request.urlopen(request, timeout=120) as source:
                with target.open("wb") as output:
                    for chunk in iter(lambda: source.read(BUFFER_BYTES), b""):
                        output.write(chunk)
                        digest.update(chunk)
            if digest.hexdigest() != expected:
                raise ValueError(f"Pinned checksum mismatch for {name}")
            print(f"Verified pinned model shard: {name}", flush=True)
            return
        except (OSError, ValueError) as exc:
            target.unlink(missing_ok=True)
            if attempt == 3:
                raise
            print(f"Retrying {name}: {type(exc).__name__}", flush=True)
            time.sleep(attempt * 10)


def existing_assets() -> dict[str, int]:
    result = subprocess.check_output(
        ["gh", "release", "view", TAG, "--repo", REPO, "--json", "assets"]
    )
    return {asset["name"]: asset["size"] for asset in json.loads(result)["assets"]}


def upload_part(part: Path, assets: dict[str, int]) -> None:
    size = part.stat().st_size
    if assets.get(part.name) == size:
        print(f"Already uploaded: {part.name}", flush=True)
        return
    for attempt in range(1, 4):
        try:
            gh("release", "upload", TAG, str(part), "--clobber")
            assets[part.name] = size
            print(f"Uploaded: {part.name} ({size} bytes)", flush=True)
            return
        except subprocess.CalledProcessError:
            if attempt == 3:
                raise
            time.sleep(attempt * 10)


def main() -> None:
    revision, hashes = pinned_model()
    shards = sorted(name for name in hashes if name.endswith(".safetensors"))
    assets = existing_assets()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        gh("release", "download", TAG, "--pattern", "SHA256SUMS.txt", "--dir", str(work))
        checksum_lines = (work / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
        for name in shards:
            shard = work / name
            download_model(name, revision, shard, hashes[name])
            checksum_lines.append(f"{hashes[name]}  {name}")
            with shard.open("rb") as source:
                index = 1
                while True:
                    part = work / f"{name}.part{index:02d}"
                    size = 0
                    digest = hashlib.sha256()
                    with part.open("wb") as output:
                        while size < PART_BYTES:
                            chunk = source.read(min(BUFFER_BYTES, PART_BYTES - size))
                            if not chunk:
                                break
                            output.write(chunk)
                            digest.update(chunk)
                            size += len(chunk)
                    if size == 0:
                        part.unlink()
                        break
                    checksum_lines.append(f"{digest.hexdigest()}  {part.name}")
                    upload_part(part, assets)
                    part.unlink()
                    index += 1
                    if size < PART_BYTES:
                        break
            shard.unlink()
        checksum_file = work / "SHA256SUMS.txt"
        checksum_file.write_text("\n".join(checksum_lines) + "\n", encoding="ascii")
        gh("release", "upload", TAG, str(checksum_file), "--clobber")
    print(f"Uploaded {len(shards)} verified model shards in release parts", flush=True)


if __name__ == "__main__":
    main()
