# Step 1: All-ratings ranker evidence

The ranker described here was subsequently tuned and promoted. See
[grid search evidence](grid_search_evidence.md) for the active settings and
latest measured quality.

The team asked to continue with recommendation quality after the candidate
audit. The local app now keeps the Option C availability and exact-filter
stage, draws up to 200 eligible films from the former 0.1/0.9 blended top 100
and the content top 100, and applies a LightGBM LambdaRank model. The new
model uses earlier high and low ratings, separate positive and negative
content similarity, signed genre preference, time-valid popularity and
catalog features. It runs only when the viewer has prior ratings and supplies
no explicit text. The text and new-viewer fallback paths are unchanged.

## Data and selection

- The only training labels came from the retained 25,388,198-row main
  `train.parquet`. A deterministic sample of 5,000 users outside the fixed
  evaluation cohort was split at 70% of each user's chronological training
  history. Every profile and positive-popularity count used events strictly
  before that query time. Future training ratings of at least 4 were positive,
  ratings of at most 2 were explicit negative, and other or unobserved ratings
  were neutral.
- Preparation retained 4,563 training queries with 927,117 candidate rows,
  including 31,669 positive and 3,648 explicit-negative candidate labels.
- Model settings were fixed before validation: LightGBM 4.6.0 LambdaRank,
  160 trees, 15 leaves, learning rate 0.05, seed 42, label gains 0/1/3.
  Validation selected the candidate source union with the highest
  Recall@10 above the cascade, breaking ties by NDCG@10. The selected union
  was the blended top 100 plus the content top 100.
- The selected union averaged 193.78 candidates per validation user and
  193.97 per test user. Its candidate Recall was 0.339733 on validation and
  0.309538 on test. These are retrieval ceilings, not achieved top-10 scores.

| Partition | Ranker | Evaluable users | Recall@10 | Hit Rate@10 | NDCG@10 |
| --- | --- | ---: | ---: | ---: | ---: |
| Validation | Previous cascade | 1,936 | 0.071767 | 0.236054 | 0.062823 |
| Validation | Selected LightGBM | 1,936 | **0.094576** | **0.334194** | **0.087589** |
| Test | Previous cascade | 1,957 | 0.056365 | 0.221768 | 0.051414 |
| Test | Selected LightGBM | 1,957 | **0.077755** | **0.313235** | **0.071563** |

The model and pool were frozen on validation before the test audit. The test
cohort had already been used in earlier project decisions, so this is a
reproducible retrospective comparison rather than a fresh untouched holdout.
The historical queries contain no description, filters or conversational
follow-ups. This evidence supports the rating-based path only.

## Local serving and provenance

The model is the 292,400-byte local file
`models/all_ratings_ranker/lightgbm.txt`, SHA-256
`ce2fb71f13beb4ea0486f71d492979e8b79a45b27a10a30577d97f19aa5567d9`.
The weight stays out of Git. `configs/all_ratings_ranker.yaml` pins this hash,
LightGBM 4.6.0, the selected pool and the selection/test receipts. Startup
fails if the weights, version, feature order or receipts differ. No cloud
service, new environment or previous ALS/FAISS/Qwen model is used.

The shared serving feature code regenerated every training and validation
feature, label, candidate ID, source flag, group, target count and baseline
array exactly. A separate offline check matched live top-10 output to the
frozen validation feature rows at indices 0, 1, 10, 100, 500, 1000 and
1935. A filtered request returned ten Comedy films of at most 100 confirmed
minutes in 0.275 seconds after startup. An explicit-text request kept the
content path; a new viewer kept the popularity path.

The final local suite passed with 15 tests and one existing Starlette/httpx
deprecation warning. Ruff lint passed and 32 Python files passed the format
check. A foreground localhost API smoke reported `ready=true`,
`ranker_loaded=true`, `loopback_only=true`, ten results, and all ten meeting
the Comedy, confirmed-runtime and 100-minute requirements. The smoke server
was stopped after the check.

## Commands and evidence

Run from `D:\UNI PROJECT` with the existing environment:

These are the commands used for this experiment. The `train` command rewrites
the local weight and selection receipt; run it again only when deliberately
retraining and prepared to validate and update the pinned serving config.

```powershell
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m scripts.train_all_ratings_ranker prepare
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m scripts.train_all_ratings_ranker train
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m scripts.train_all_ratings_ranker test
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m scripts.verify_ranker_serving
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m pytest -q
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m ruff check .
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m ruff format --check .
```

Receipts: `reports/evidence/all_ratings_ranker_preparation.json`,
`reports/evidence/all_ratings_ranker_selection.json` and
`reports/evidence/all_ratings_ranker_test.json`. The prior split is physically
present only as an ignored local artifact following the blocked cleanup; it
is required to reproduce the historical evaluation. The local tester needs
only the verified serving bundle and the pinned new weight.
