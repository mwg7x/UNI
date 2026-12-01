# Clean-copy handoff — 29 November 2026

The shareable copy at `C:\Users\MOS3AD\Documents\MovieRecommender_Friend`
was built from the current project. It includes the active Qwen3-8B snapshot,
selected cascade bundle, selected LightGBM ranker and receipts, current code,
tests, and evidence, but excludes legacy weights, raw downloads, training
scripts, caches, and the original user's `.env` token. It measured 15.49 GB
before test caches. Relative paths allow it to be moved on a Windows PC.

Checks in the existing `subway_rl` environment on the original PC:

```text
python -m pytest -q               -> 50 passed, 1 existing warning (139.15 s)
python -m ruff check .            -> All checks passed
python -m ruff format --check .   -> 44 files already formatted
```

A separate personal copy launched and passed real local Qwen/API requests for
Pixar and Tom Holland films. This shareable folder has not been run on the
friend's hardware or new Python environment. The old `D:\UNI PROJECT` folder
was not deleted: automatic approval review rejected the deletion before it
ran.
