# Final processed dataset

**Yes, the final dataset is on GitHub.** It is stored as a downloadable
[standalone dataset Release](https://github.com/Mos3ad10/UNI/releases/tag/final-dataset-2026-11-30)
and is also inside the
[complete runnable bundle Release](https://github.com/Mos3ad10/UNI/releases/tag/full-local-bundle-2026-11-29).
The large Parquet files are not in the Git Code tab. A source-code clone by
itself does not contain the dataset.

The standalone archive is `MovieRecommender_Final_Dataset.tar` (228,147,200
bytes; SHA-256:
`739f03b25057ee4fafdf48cf3345677ac3442d1c3580003055830ea6dc51d487`). Its top-level
path is `data/processed/course_cascade/`, containing `current.json` and the
selected version directory. The selected directory contains:

| File | Purpose |
| --- | --- |
| `movie_catalog.parquet` | Final serving catalog with film metadata. |
| `train.parquet` | Selected rating-history training split used by the cascade. |
| `train_feature_events.parquet` | Rating events used for final ranker features. |
| `movie_availability.parquet` | Release availability information for filtering. |
| `sample_movie_catalog.parquet` | Small catalog sample for inspection. |
| `serving_manifest.json` | SHA-256 hashes for the four required serving Parquet files. |
| `manifest.json` | Bundle provenance and selection metadata. |

The Release also has a separate 1,128,299-byte companion asset,
`grid_32ca5ec2cd5744a1.txt`: the selected LightGBM ranker weight. It is
**not** inside the dataset TAR. The new-PC setup downloads it and verifies
the SHA-256 pinned in `configs/all_ratings_ranker.yaml`.

To inspect the data separately on Windows, download the archive and its
`SHA256SUMS.txt` file from the standalone Release. Verify the archive's SHA-256
before extraction, then extract into an empty folder:

```powershell
$datasetArchive = Join-Path $env:USERPROFILE 'Downloads\MovieRecommender_Final_Dataset.tar'
$checksumFile = Join-Path $env:USERPROFILE 'Downloads\SHA256SUMS.txt'
$expected = ((Get-Content -LiteralPath $checksumFile)[0] -split '\s+')[0]
$actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $datasetArchive).Hash
if ($actual -ne $expected) { throw 'Dataset checksum mismatch' }
$datasetDir = Join-Path $env:USERPROFILE 'Documents\MovieRecommender_Final_Dataset'
New-Item -ItemType Directory -Path $datasetDir -ErrorAction Stop
tar -xf $datasetArchive -C $datasetDir
```

The checksum check must pass before extraction. The command creates
`Documents\MovieRecommender_Final_Dataset\data\processed\course_cascade`;
choose another empty destination if that path already exists. For a runnable
app, use [SETUP_ON_ANOTHER_PC.md](SETUP_ON_ANOTHER_PC.md) instead. It downloads
this dataset and the ranker into the correct project folders, then checks for
the Ollama launcher separately checks its installed qwen3:4b model. Default
setup does not download the legacy Transformers Qwen3-8B snapshot.

This is the **final processed serving dataset**, not the original raw
MovieLens or IMDb source downloads. The selected LightGBM and Qwen3-8B
weights are models, not dataset files; the ranker is a separate asset here
and both models are also in the complete bundle. The
catalog has MovieLens and IMDb-derived information. Review their linked terms
in [README.md](README.md) before redistribution.
