# Qwen request-analysis lab map

The team's task is to turn a viewer's plain-English movie request into the
validated chat preference patch. Qwen3-8B interprets the request; the existing
cascade selects titles from the verified local catalog. Qwen does not invent
catalog IDs, select films, or replace the recommender.

| Lab | Deliverable in this project | Current evidence / next artifact |
| --- | --- | --- |
| 1 | Proposal: problem, roles, dataset, base model, metric | This document; the team must add member names to the proposed roles below. |
| 2 | Confirmed local Qwen3-8B and reproducible labeled request split | Pinned base revision in `src/llm/local_qwen.py`; new generator and ignored JSONL splits. |
| 3 | End-to-end inference baseline and qualitative errors | Existing local API/Streamlit; frozen request-analysis holdout results. |
| 4 | Zero-shot, few-shot, and step-by-step prompting comparison | Same Qwen weight and held-out examples; strict JSON/state metric. |
| 5 | Training loop or ablation | Reproducible QLoRA training run and a no-adapter comparison. |
| 6 | QLoRA adapter with before/after result | Ignored adapter files, pinned hashes, and held-out comparison. |
| 7 | Integrated, demo-ready system | Existing API/UI plus the selected parser configuration and a live sample request. |

## Proposal and roles

- **Problem:** Incorrect request interpretation can turn a disliked sitcom into
  a Comedy ban or turn a title into unrelated word matches. The parser must
  identify intent, title sentiment, counts, genre, date, runtime and rating
  limits, and follow-up changes without inventing constraints.
- **Dataset:** Small, reproducible synthetic requests generated from the
  project's supported rules, with disjoint wording templates for training,
  validation and test. Synthetic labels are not real user language and cannot
  prove production accuracy. Keep JSONL splits under ignored `data/processed/`.
- **Base model:** Local pinned Qwen3-8B, revision
  `b968826d9c46dd6066d109eabc6255188de91218`, loaded offline in 4-bit
  on the existing `subway_rl` environment and RTX 4070. No Ollama or cloud LLM.
- **Primary metric:** Exact validated request-state accuracy on a held-out
  split. Also report JSON/validation success and per-field accuracy, especially
  unsupported title and inferred-genre errors. Use the same examples for each
  prompting variant and before/after adapter comparison.
- **Suggested team roles:** data/label owner; Qwen prompting and training owner;
  evaluation and integration owner. Member names remain for the team to fill.

## Acceptance guard

Only promote a new parser if its held-out request-state accuracy improves over
the current parser without weakening catalog grounding, exact filters or
unsupported-title handling. Report all numbers from actual runs. If QLoRA
does not pass, keep the pinned base parser in the app and present the adapter
as a documented experiment.

## 28 November results

The deterministic dataset contains 99 training, 10 validation and 10 test
requests. These are synthetic and small. The dataset generator, split hashes,
adapter receipt and per-request outputs are in `scripts/build_qwen_request_dataset.py`
and `reports/evidence/qwen_request_*.json` / `qwen_requests_*.json`.

| Configuration | Validation exact / 10 | Untouched test exact / 10 |
| --- | ---: | ---: |
| Base, short zero-shot prompt | 2 | 1 |
| Base, current detailed prompt with examples | 10 | 7 |
| Base, detailed prompt plus private step checklist | 10 | 9 |
| QLoRA adapter, short zero-shot prompt | 6 | 5 |
| QLoRA adapter, current detailed prompt | 10 | 7 |

Exact means the final validated state, intent, and numbered-film selection all
match the label. Invalid parser output counts as wrong. The checklist is a
CoT-style prompting experiment with Qwen thinking mode disabled; no reasoning
transcript was requested or scored. The test split was opened after the
validation comparison. The adapter improved the short prompt but did not beat
the existing detailed prompt. Validation ties are resolved in favor of the
already deployed parser, so **the adapter is not promoted**. The test result
supports keeping that decision. A larger human-labeled set is needed before
claiming accuracy for real users.

The QLoRA experiment trained one epoch on a fixed, balanced 39 of the 99
training examples, using LoRA rank 8 on Qwen's `q_proj` and `v_proj`, alpha 16,
learning rate 0.0002, gradient accumulation 8, and the existing 4-bit NF4 base.
The adapter is saved outside Git at `models/adapters/qwen_request_analysis_v1/`.
The first attempt on all 99 examples stalled after example 80 near GPU memory
capacity and was stopped without saving a checkpoint. The 39-example run
completed and has a hash receipt; its measured mean training loss is in that
receipt. The frozen base model was not changed.

The untouched test exposed three request-interpretation errors in the existing
parser. Narrow validation rules now correct an inferred genre in a named-film
similarity request, a mistaken genre exclusion in a request for the least-rated
films of that genre, and an IMDb ceiling phrased as “nothing above.” Replaying
the saved Qwen outputs through these new rules passes all 10 known test cases;
this is a **regression check on seen errors**, not a new independent accuracy
estimate. Three focused tests cover the rules. The app continues using the
current detailed Qwen prompt and the existing cascade.
