# Cascade-only cleanup evidence

User request: remove all old models, training, source downloads, code and
reports not needed to run the cascade. Work performed on branch
`codex/cascade-only`.

The four required serving Parquet files were placed together in the selected
course bundle. `serving_manifest.json` records SHA-256 for each file and the
original catalog/split manifest digests. The active loader verifies all four
before starting. Legacy model choices were removed from the tester and CLI.
The digest list is also saved in
[cascade_serving_manifest.json](evidence/cascade_serving_manifest.json).
Tracked historical source, training scripts, configurations, reports and
tests were removed with `git rm`; Git history can recover source code.

Automated deletion of ignored physical model/data trees was attempted with
workspace path checks. The execution policy rejected both the broad
recursive removal and a narrower named `models/llm` removal before either
command ran. Thus the old model weights/downloads and unrelated raw/interim
data remain on disk. Their removal is **BLOCKED** in this environment. No
claim is made that disk space was reclaimed. The retained cascade bundle
must not be deleted.

See the latest `STATUS.md` for the test and local HTTP verification results.

## Verification commands and results

All Python commands used
`C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe` from
`D:\UNI PROJECT`.

| Command or check | Result |
|---|---|
| `-m pytest -q` | 7 passed, 1 dependency warning |
| `-m ruff check .` | All checks passed |
| `-m ruff format --check .` | 25 files formatted |
| `-m scripts.start_test_ui --no-open` | API and Streamlit started on 127.0.0.1 |
| `GET /api/v1/health`, Streamlit health | Ready; HTTP 200 |
| Constrained `POST /api/v1/recommend` | 10 cascade movies, all within 100 minutes; HTTP 200 |
| Request with removed `qwen` profile | HTTP 422 |

`models/` and old `data/` subtrees remain physically present because the
automatic approval review blocked recursive deletion as a policy action,
even for the named `models/llm` target. The active code cannot select these
old models. Their physical removal requires the user to delete them outside
this blocked tool action.

The pending ignored paths are the legacy children of `models/`,
`data/raw/`, `data/interim/`, `data/samples/`, the children of
`data/processed/` other than `course_cascade/`, and old caches. Keep
`models/base/Qwen3-8B/`, the selected LightGBM weight under
`models/all_ratings_ranker/`, and the entire `course_cascade/` folder.

## 29 November 2026 renewed cleanup attempt

The viewer again authorized deletion of old files to make the project easier
to share. Read-only inventory showed about 38.1 GB across project folders:
28.22 GB in `models/`, 6.15 GB in `data/`, and 3.73 GB in `.cache/`. The active
Qwen3-8B snapshot, selected cascade bundle, selected LightGBM weight, and
two ranker selection/test receipts were identified as required for serving.
Three project-owned local processes were stopped before the attempted cleanup.

A PowerShell command enumerating explicit legacy paths, checking each resolved
path stayed within `D:\UNI PROJECT`, and removing them was rejected by
automatic approval review before execution. A narrower command targeting only
the old `models/all_ratings_ranker/lightgbm.txt` with the same path check was
also rejected before execution. No files were deleted. Read-only checks
confirmed that the old ranker, `models/als/`, and `data/raw/` still exist; the
active Qwen, cascade bundle, and selected ranker also remain. D: free space
was still about 18.1 GB. The local API, Streamlit UI, and metadata helper were
restarted with `python -m scripts.start_test_ui --no-open`; the launcher
reported all three ready with posters enabled.
