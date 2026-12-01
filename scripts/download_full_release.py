"""Download, verify, and restore the pinned public GitHub release.

Run from a Git checkout with Python 3.10 or later. This script uses only the
standard library, so it works before the project dependencies are installed.
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

from scripts.assemble_release import CORE, assemble, digest_file

REPOSITORY = "Mos3ad10/UNI"
RELEASE_TAG = "full-local-bundle-2026-11-29"
USER_AGENT = "UNI-movie-recommender-installer"
BUFFER_BYTES = 8 * 1024 * 1024


def open_url(url: str, *, start: int = 0):
    headers = {"User-Agent": USER_AGENT}
    if start:
        headers["Range"] = f"bytes={start}-"
    request = urllib.request.Request(url, headers=headers)
    return urllib.request.urlopen(request, timeout=120)


def release_assets(tag: str = RELEASE_TAG) -> list[dict]:
    api_url = f"https://api.github.com/repos/{REPOSITORY}/releases/tags/{tag}"
    with open_url(api_url) as response:
        release = json.load(response)
    if release.get("draft") or release.get("tag_name") != tag:
        raise ValueError("The pinned release is unavailable")
    assets = release.get("assets", [])
    if not assets or any(asset.get("state") != "uploaded" for asset in assets):
        raise ValueError("The pinned release is incomplete")
    return assets


def parse_checksums(path: Path) -> dict[str, str]:
    checksums = {}
    for line in path.read_text(encoding="ascii").splitlines():
        checksum, name = line.split("  ", 1)
        if name in checksums or len(checksum) != 64:
            raise ValueError("Invalid or duplicate entry in SHA256SUMS.txt")
        checksums[name] = checksum
    return checksums


def download_asset(asset: dict, destination: Path, expected: str | None) -> Path:
    name = asset["name"]
    target = destination / name
    expected_size = asset["size"]
    remote_digest = asset.get("digest")
    if remote_digest and expected and remote_digest != f"sha256:{expected}":
        raise ValueError(f"GitHub's checksum differs from the release manifest: {name}")
    if target.is_file():
        if target.stat().st_size == expected_size and (
            expected is None or digest_file(target) == expected
        ):
            print(f"Already verified: {name}", flush=True)
            return target
        raise ValueError(f"Existing file is incomplete or incorrect: {target}")

    partial = destination / f"{name}.partial"
    for attempt in range(1, 6):
        start = partial.stat().st_size if partial.exists() else 0
        if start > expected_size:
            partial.unlink()
            start = 0
        if start == expected_size:
            actual = digest_file(partial)
            if expected is None or actual == expected:
                if not remote_digest or remote_digest == f"sha256:{actual}":
                    os.replace(partial, target)
                    print(f"Downloaded and verified: {name}", flush=True)
                    return target
            partial.unlink()
            start = 0
        try:
            with open_url(asset["browser_download_url"], start=start) as response:
                if start and (
                    response.status != 206
                    or not response.headers.get("Content-Range", "").startswith(f"bytes {start}-")
                ):
                    partial.unlink()
                    raise ValueError(f"Server did not honor download resume for {name}")
                with partial.open("ab" if start else "wb") as output:
                    for chunk in iter(lambda: response.read(BUFFER_BYTES), b""):
                        output.write(chunk)
            if partial.stat().st_size != expected_size:
                raise OSError(f"Incomplete download: {name}")
            actual = digest_file(partial)
            if expected and actual != expected:
                partial.unlink()
                raise ValueError(f"Checksum mismatch: {name}")
            if remote_digest and remote_digest != f"sha256:{actual}":
                partial.unlink()
                raise ValueError(f"GitHub checksum mismatch: {name}")
            os.replace(partial, target)
            print(f"Downloaded and verified: {name}", flush=True)
            return target
        except (OSError, ValueError, urllib.error.URLError) as exc:
            if attempt == 5:
                raise RuntimeError(f"Could not download {name} after five attempts") from exc
            print(f"Retrying {name} ({type(exc).__name__})", flush=True)
            time.sleep(min(30, attempt * 5))
    raise RuntimeError(f"Could not download {name}")


def download_and_restore(destination: Path, *, download_only: bool = False) -> Path:
    assets = release_assets()
    asset_by_name = {asset["name"]: asset for asset in assets}
    if len(asset_by_name) != len(assets) or "SHA256SUMS.txt" not in asset_by_name:
        raise ValueError("Release assets are missing or have duplicate names")
    destination.mkdir(parents=True, exist_ok=True)
    checksum_path = download_asset(asset_by_name["SHA256SUMS.txt"], destination, None)
    checksums = parse_checksums(checksum_path)
    required = {CORE} | {name for name in checksums if ".safetensors.part" in name}
    if set(asset_by_name) != required | {"SHA256SUMS.txt"}:
        raise ValueError("Release assets do not match the checksum manifest")
    for name in sorted(required):
        download_asset(asset_by_name[name], destination, checksums[name])
    if download_only:
        print(f"Verified all release downloads in {destination}")
        return destination
    return assemble(destination)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--destination",
        type=Path,
        default=Path.home() / "Downloads" / "MovieRecommender_GitHub_Bundle",
        help="Folder for release downloads and the restored project",
    )
    parser.add_argument("--list-only", action="store_true", help="Show release assets")
    parser.add_argument("--download-only", action="store_true", help="Download without restoring")
    args = parser.parse_args()
    if args.list_only:
        assets = release_assets()
        for asset in assets:
            print(f"{asset['name']}  {asset['size']:,} bytes")
        print(f"{len(assets)} assets, {sum(asset['size'] for asset in assets):,} bytes total")
    else:
        download_and_restore(args.destination.resolve(), download_only=args.download_only)


if __name__ == "__main__":
    main()
