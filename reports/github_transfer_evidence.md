# GitHub transfer evidence — 30 November 2026

## Published locations

- Source and setup guide: <https://github.com/Mos3ad10/UNI>
- Complete runnable bundle: <https://github.com/Mos3ad10/UNI/releases/tag/full-local-bundle-2026-11-29>
- Final processed dataset alone: <https://github.com/Mos3ad10/UNI/releases/tag/final-dataset-2026-11-30>

The Git checkout holds source code and instructions. The GitHub Releases hold
the large binary files. The complete bundle has 14 uploaded assets totaling
16,627,462,962 bytes: one core TAR, 12 Qwen shard parts, and SHA256SUMS.txt.
The core TAR contains the final processed data and selected LightGBM ranker.
The standalone dataset Release has two uploaded assets: the dataset TAR and
its checksum file. The dataset TAR is 228,147,200 bytes and contains eight
files under `data/processed/course_cascade/`. Its SHA-256 is
`739f03b25057ee4fafdf48cf3345677ac3442d1c3580003055830ea6dc51d487`.

## Verification performed

1. The local standalone TAR was opened and all entries were checked to be
   under `data/processed/course_cascade/`. It contained the selected
   `current.json`, four required serving Parquet files, a sample Parquet file,
   and two manifests. SHA-256 of each required serving Parquet file matched
   `serving_manifest.json`.
2. The GitHub Release API reported both Releases public and every asset in
   the `uploaded` state. GitHub's `digest` for the standalone dataset TAR
   matched the local SHA-256, and the uploaded `SHA256SUMS.txt` bytes matched
   the local checksum file. The complete bundle's 14 asset digests had already
   been checked against its release manifest.
3. `python -m scripts.download_full_release --list-only` listed the 14 live
   complete-bundle assets and their 16,627,462,962-byte total.
4. A small-file integration simulation of the downloader and restore scripts
   downloaded a fake core archive and five fake model shards, verified each
   checksum, restored the folder, and checked its files. Separate checks
   covered partial-download resume and already verified files.
5. `conda run -n subway_rl python -m ruff check scripts/download_full_release.py`
   passed. The corresponding `ruff format --check` reported one file already
   formatted.

## Scope and remaining check

The standalone Release is the **final processed serving dataset**, not the
original raw MovieLens or IMDb downloads. The complete Release also contains
the selected ranker and Qwen weights. Neither Release contains the owner's
private `.env` token. The new downloader and full 16.6 GB bundle have not been
tested on a second PC or GPU; the receiving agent must perform the steps in
`SETUP_ON_ANOTHER_PC.md` and report that PC's actual results.
