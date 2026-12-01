# Cascade ranking improvement

The user asked to improve the cascade after its measured Recall@10 was 2.48%.
Stage one still enforces exact catalog filters. Stage two now combines a
normalized signed TF-IDF content score with `log1p` popularity from positive
training ratings strictly before each query. With no explicit text, the
validation-selected score is **0.1 content + 0.9 popularity**. Explicit text
retains content-only ranking to honor the viewer's stated taste. The text
path was not measured by this historical no-text cohort.

The evaluator reconstructed the original chronological cohort: 2,048
eligible users selected with the fixed seed 42, first held-out timestamp
per user, prior training history only, prior watched exclusions, rating
at least 4 for relevance, and catalog availability. It used the already
existing split, so the test is a reused retrospective comparison.

| Partition and method | Evaluable users | Recall@10 | Hit Rate@10 | NDCG@10 |
|---|---:|---:|---:|---:|
| Validation, content-only | 1,936 | 0.030002 | 0.139463 | 0.029873 |
| Validation, selected blend | 1,936 | 0.071767 | 0.236054 | 0.062823 |
| Test, content-only | 1,957 | 0.024781 | 0.122126 | 0.024435 |
| Test, selected blend | 1,957 | **0.056365** | **0.221768** | **0.051414** |

The validation grid used content weights 0, .1, .25, .5, .75 and 1.
The selection rule was highest Recall@10 with positive content weight,
then NDCG@10, then smaller weight for ties. The selected .1 setting and
validation receipt were frozen before the final test. The new result is
roughly 2.27 times the old cascade Recall@10; it is still below the
historical 10.02% of the removed ALS/Nomic/MF service, measured earlier
on the same test cohort. No result here establishes conversational quality.

Evidence: [validation grid](evidence/cascade_quality_validation.json),
[selection](evidence/cascade_quality_selection.json), and
[final test](evidence/cascade_quality_test.json). The
[identity receipt](evidence/cascade_quality_identity.json) pins the ranker,
evaluator, configuration and these result files.

Verification used the existing `subway_rl` Python environment:

| Command or check | Result |
|---|---|
| `-m scripts.evaluate_cascade_quality --partition validation` | 2,048 cohort users; 1,936 evaluable; selected .1 on Recall@10 |
| `-m scripts.evaluate_cascade_quality --partition test --selected-weight 0.1` | 2,048 cohort users; 1,957 evaluable; baseline and selected blend reported |
| `-m pytest -q` | 8 passed, 1 dependency warning |
| `-m ruff check .` and `-m ruff format --check .` | Passed; 26 files formatted |
| `-m scripts.start_test_ui --no-open` and local HTTP checks | API ready, Streamlit HTTP 200, ten filtered films within 100 minutes |

The test inputs remain in the old ignored chronological-split directory.
If that directory is later deleted, the saved metrics and hashes remain,
but reproducing this evaluation requires restoring the matching split.
