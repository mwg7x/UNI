# LightGBM grid search evidence

The user requested grid search for the rating-based LightGBM ranker. The
availability, watched-film, genre, year, runtime and IMDb gates, candidate
union, 15-feature schema, training data and 4.6.0 LightGBM version were held
fixed. Only the ranker's learning settings changed. Qwen was not trained or
used in this search.

## Search and selection

The saved training cache has 4,563 queries from users excluded from the
historical validation/test cohort. A seed-42 split used 3,651 queries for
fitting and 912 for grid selection. For each of 36 combinations, the model
was trained to 320 trees and checked at 80, 160 and 320 trees, making 108
parameter settings:

| Setting | Tried values | Selected |
| --- | --- | ---: |
| Learning rate | 0.03, 0.05, 0.1 | **0.1** |
| Maximum leaves per tree | 7, 15, 31 | **31** |
| Minimum examples per leaf | 40, 80 | **80** |
| L2 regularization | 0, 5 | **5** |
| Trees | 80, 160, 320 | **320** |

The selection rule was highest macro Recall@10 on the 912 tuning queries,
then NDCG@10, then fewer trees. The winning tuning Recall@10 was 0.089130.
The selected settings were retrained on all 4,563 training queries. The
original 160-tree model remained untouched during the search.

| Cohort | Model | Recall@10 | Hit Rate@10 | NDCG@10 |
| --- | --- | ---: | ---: | ---: |
| Validation, 1,936 users | Original | 0.094576 | 0.334194 | 0.087589 |
| Validation, 1,936 users | Tuned | **0.097297** | **0.347107** | **0.090526** |
| Test, 1,957 users | Original | 0.077755 | 0.313235 | 0.071563 |
| Test, 1,957 users | Tuned | **0.082679** | **0.333674** | **0.075861** |

The tuned weight and pool were frozen on validation before the test audit.
The test split had already been used for earlier decisions, so it is a
reproducible historical comparison rather than an untouched holdout.

On the 1,957 paired test users, the tuned model increased Recall@10 by
0.004924, Hit Rate@10 by 0.020439 and NDCG@10 by 0.004298. A 2,000-draw
user-level bootstrap gave 95% intervals of [-0.000170, 0.010103] for the
Recall difference, [0.007154, 0.033738] for Hit Rate, and
[0.000967, 0.007694] for NDCG. The Recall interval narrowly crosses zero;
the other two are positive. The search result is the best among the 108
settings tried, not a claim of a global optimum. The selected tree count was
at the upper edge of the grid.

## Serving and artifacts

The active 320-tree model has 9,920 leaves and is the ignored local file
`models/all_ratings_ranker/grid_32ca5ec2cd5744a1.txt` (1,128,299 bytes).
Its SHA-256 is
`32ca5ec2cd5744a1cf2cd8bccc6852869646751ac7433b6731930df22d796031`.
`configs/all_ratings_ranker.yaml` pins that weight, the model version, the
validation receipt and the test receipt. Startup fails if their hashes or
the feature schema differ. The previous 160-tree weight is retained locally
for a reproducible paired comparison; neither weight is in Git.

The serving model reproduced the frozen validation top ten at indices
0, 1, 10, 100, 500, 1000 and 1935. The existing exact-filter, typed-text
and new-viewer paths remain unchanged. These historical metrics cover
rating-based requests without typed text; conversational behavior is still
separate work.

A foreground localhost API smoke reported `ready=true`,
`ranker_loaded=true`, `loopback_only=true`, and ten Comedy recommendations
all within the confirmed 100-minute limit. The server was stopped after the
check. The full local test suite passed with 18 tests and one existing
Starlette/httpx deprecation warning; Ruff lint and the 34-file format check
passed.

## Reproduction and checks

From `D:\UNI PROJECT`, using the existing `subway_rl` environment:

```powershell
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m scripts.grid_search_all_ratings_ranker search
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m scripts.grid_search_all_ratings_ranker validate
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m scripts.grid_search_all_ratings_ranker test
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m scripts.verify_ranker_serving
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m pytest -q
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m ruff check .
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m ruff format --check .
```

The grid code refuses to reuse a progress file for different input hashes.
After promotion, the `validate` and `test` stages still verify and compare
against the preserved original 160-tree weight. The full result grid and
frozen receipts are in `reports/evidence/all_ratings_grid_search.json`,
`reports/evidence/all_ratings_grid_validation.json` and
`reports/evidence/all_ratings_grid_test.json`. Training caches and both
weights stay out of Git. The environment has not been replaced.
