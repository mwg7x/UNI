# Cascade candidate audit and local Qwen challenger

## Retrieval ceiling

The fixed chronological cohort contains 2,048 users. A target counts as relevant
when the held-out rating is at least 4 stars and the film was available and
unwatched at query time. Candidate Recall is the fraction of each evaluable
user's relevant films present anywhere in the pool, averaged over users. Hit
Rate is the fraction of evaluable users with at least one relevant film in the
pool. These are retrieval ceilings, not final top-10 recommendation accuracy.

The validation-selected cascade blend (0.1 content, 0.9 time-valid positive
popularity) generated these results:

| Partition | Pool | Evaluable users | Recall | Hit Rate |
| --- | --- | ---: | ---: | ---: |
| Validation | Current top 10 | 1,936 | 0.071767 | 0.236054 |
| Validation | Current top 100 | 1,936 | 0.289784 | 0.611054 |
| Test | Current top 10 | 1,957 | 0.056365 | 0.221768 |
| Test | Current top 100 | 1,957 | 0.266949 | 0.617271 |

Among the validation methods capped at 100 candidates, the current blend's
top 100 had the highest Recall. The union of 100 content and 100 popularity
candidates reached 0.339567 Recall and 0.697314 Hit Rate, but it averaged
196.09 candidates and was therefore outside the predeclared 100-film budget.
The test selection was frozen in
`reports/evidence/cascade_candidate_selection.json` before opening test.

The test split has been used in prior project work, so this is a reproducible
comparison rather than a fresh untouched holdout. The cohort has no user
prompt text or typed filters. These results therefore cover historical-rating
recommendations, not the future conversational experience.

## Qwen challenger

The local Qwen3-8B snapshot at revision
`b968826d9c46dd6066d109eabc6255188de91218` is retained physically but
is not loaded by the active app. An isolated experiment uses it to reorder the
frozen top 100. It receives the latest 20 historical ratings, including low
ratings, and candidate title, genre and year. It receives no held-out labels,
and candidate order is shuffled per user. It may output only candidate IDs;
malformed or incomplete output is filled from the cascade top 10.

The experiment verifies local snapshot SHA-256 digests against the earlier
verified manifest, blocks network sockets, uses the existing `subway_rl` CUDA
environment and does not retrain or replace the cascade. The sampled users
are chosen by a fixed hash of user ID before labels are inspected.

## Validation probe result

The preselected 24-user sample had 21 evaluable users. The cascade and Qwen
were measured on the same users and the same frozen 100 candidates. A relevant
film appeared in the candidate pool for eight users, with mean candidate
Recall 0.226379.

| Ranker | Recall@10 | Hit Rate@10 | NDCG@10 | Users with a top-10 hit |
| --- | ---: | ---: | ---: | ---: |
| Current cascade | 0.023148 | 0.142857 | 0.023261 | 3/21 |
| Qwen3-8B prompt trial | 0 | 0 | 0 | 0/21 |

The Qwen response supplied ten valid candidate IDs for 20 of 21 evaluable
users. One response exceeded the 96-token cap before closing its JSON array;
the parser therefore used the cascade fallback. This did not rescue Qwen's
quality result. Median generation time was 12.75 seconds, and the slowest
request took 188.11 seconds on the local RTX 4070. These timings exclude
model loading and the cascade candidate calculation.

This small validation probe rules out **this specific prompt and generation
setup** as a replacement for the current cascade. It does not establish that
all Qwen reranking designs would fail. Qwen was not tested on the historical
test cohort or promoted to the app. Its potential use for conversational
query understanding and explanations has not been evaluated here.

## Reproduction

Use the existing `subway_rl` environment from the project root:

```powershell
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m scripts.evaluate_cascade_candidates --partition validation
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m scripts.evaluate_cascade_candidates --partition test --selected-method selected100
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m scripts.experiment_qwen_rerank --users 24
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m pytest -q
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m ruff check .
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m ruff format --check .
```

Machine-readable evidence is in `reports/evidence/cascade_candidates_validation.json`,
`reports/evidence/cascade_candidate_selection.json`,
`reports/evidence/cascade_candidates_test.json` and
`reports/evidence/qwen_rerank_validation.json`. The snapshot hashes checked by
the challenger are in `scripts/experiment_qwen_rerank.py` and match the earlier
verified manifest in Git history.

Verification completed with 13 tests passed, Ruff lint passed and 29 Python
files formatted. Pytest emitted one existing Starlette/httpx deprecation
warning. The prior automated deletion block on ignored historical downloads
and weights remains documented in `reports/cascade_only_cleanup.md`; it did
not affect this isolated local trial.
