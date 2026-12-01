# Ollama source release — 1 December 2026

## Scope and authorization

The user selected **local Ollama qwen3:4b**, authorized end-to-end fixes and
source publication to **Mwg7x/UNI**, and requested Arabic explanation and
discussion answers without further design questions. No data selection,
ranker weights, historical metrics or LLM training changed.

## Changes

- Ollama is now the default for direct runtime and new-PC setup. The legacy
  pinned Transformers backend is explicit opt-in only.
- Startup checks the selected installed model and logs its digest. Unknown
  backends fail explicitly. Reusing an API requires a matching source root,
  backend, model and an owned process.
- Ollama uses constrained JSON Schema with allowed genre names plus examples.
  Explicit four-digit years are retained, including requests outside 1800–2099.
  Unambiguous viewer clauses resolve duplicate like/dislike assignments;
  single parsed sentiments remain untouched. Explicit actor/company credit
  cues cannot silently disappear when the parser omits the field.
- Dataset verification now anchors to the source-controlled serving receipt;
  the original archive SHA is pinned. Ranker/evidence hashes are unchanged;
  Git preserves the exact pinned receipt bytes.
- New-PC instructions and setup script use uv and the locked dependencies.
  CPU PyTorch supports retained tests/backend; Ollama manages its own GPU use.
- Added a Windows GitHub Actions workflow. The old workflow for publishing
  upstream 8B weights is archived outside `.github/workflows`.
- Added Arabic architecture, algorithms, metrics, demo and 32 discussion Q&As.
  Private settings, caches, environment, data and weights are excluded from Git.

## Automated verification

Commands from the project root:

```powershell
UNI\Scripts\python.exe -m pytest -q
UNI\Scripts\python.exe -m ruff check src scripts tests
UNI\Scripts\python.exe -m scripts.bootstrap_new_pc --check-only
$env:UV_PROJECT_ENVIRONMENT = 'UNI'
uv sync --locked --dry-run
```

- Final complete suite: **78 passed**, **0 failures**, **156.83 seconds**.
  One existing Starlette/httpx TestClient deprecation warning remains.
- Ruff: **all checks passed**. The 12 changed Python files also passed format checks.
- Dataset and selected ranker checks: **True**. No 8B snapshot was required.
- Locked environment: **89 packages checked; no changes required**.
- PowerShell parser accepted `Run-Ollama.ps1` and `scripts/setup_uni.ps1`.
- New behavior was covered with failing tests before implementation, including
  backend defaults, unknown backend errors, launcher identity mismatches,
  self-consistent dataset modification, future years, sentiment conflicts,
  negation preservation, explicit credit cues and structured Ollama transport.
- Independent code review found service reuse and dataset anchoring issues;
  both were fixed. A polarity regression found in review was narrowed to
  duplicate conflicts; the existing series-preference test and new negation
  tests passed. The last targeted reviewer check passed 30 tests and found no
  important remaining issue in that delta.

## Assets and model

- Dataset version: `d9a9e30261317b95`.
- Catalog: **87,585 titles**, including **71,317** `movie` records.
- Serving `train.parquet`: **25,388,198 ratings**, **200,669 users**,
  **71,258 rated titles**, rating scale 0.5–5. These are serving-file counts,
  not the LightGBM query-training sample size.
- Estimated runtimes: **227**, filled with **92 minutes**, visibly flagged.
- Ranker: `grid_32ca5ec2cd5744a1.txt`, original SHA-256
  `32ca5ec2cd5744a1cf2cd8bccc6852869646751ac7433b6731930df22d796031`.
- Ollama model: `qwen3:4b`, observed digest
  `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`.

The laptop had two Ollama model directories. A server started with the inherited
`OLLAMA_MODELS=D:\OllamaModels` could not see qwen3:4b, which existed under
the user's `.ollama/models`. That task-started server was stopped after the
mismatch; the final verified local server exposed the existing model with the
expected digest. No user/system environment was changed. The preflight
correctly exposed this mismatch. New-PC instructions
explain the server-side model-directory setting.

## Limits

Most integration chat tests use a scripted parser; transport tests use mocks.
The separate real Ollama checks below are finite examples, not a language
benchmark. Existing ranking results use a reused test cohort, not a fresh
holdout. No broad accuracy, latency guarantee or production/multi-user
acceptance is claimed. The app stays local; GitHub hosts its source.
Dataset/model downloads remain upstream, with original provenance and terms.

## Live Ollama verification

All nine real HTTP conversation checks passed after the final API restart.
API, UI and metadata health returned ready/OK; the API reported Ollama
qwen3:4b, loaded cascade/ranker and the loopback guard.

| Request | Count / mode | Seconds |
| --- | --- | ---: |
| Show me three action films under two hours | 3 / popularity | 13.96 |
| No comedy please | 3 / popularity | 7.67 |
| Give me the top five films in 2024 | 4 / imdb_highest | 8.65 |
| I like The Matrix and dislike Titanic. Recommend three films | 3 / preferences | 24.86 |
| I liked The Matrix and disliked Titanic. Recommend five films. | 5 / preferences | 25.29 |
| Give me the top three Pixar films from 2010 to 2020 | 3 / imdb_highest | 11.42 |
| Recommend five films released in 3000 | 0 / popularity | 8.53 |
| Show me films starring Zzznonexistent Actor | 0 / unavailable_actor | 14.9 |
| Show me films produced by Zzznonexistent Studio | 0 / unavailable_company | 15.33 |

The action request and follow-up met count/runtime/genre limits; 2024 results
were exactly that year and IMDb-descending. Only four catalog films met the
requested five; the reply disclosed the shortage. Temporary likes/dislikes
used the preferences path. Pixar results retained 2010–2020 bounds and the
verified company path; year 3000 returned zero. Unknown actor/studio requests
returned explicit no-match responses with no films.

Raw sanitized results: [live evidence](evidence/ollama_release_live_checks.json).
Timings include the actual local service conditions and are example measurements,
not a performance guarantee.

## UI verification

Streamlit AppTest rendered discovery with no exceptions or error elements,
rendered a title search for The Matrix, opened the recommendation screen and
submitted a real Ollama-backed action-under-two-hours request. It displayed
three eligible Action results. This exercised UI → API → Ollama → catalog → UI.
The bare test runner emits expected missing-ScriptRunContext warnings; the
app itself showed no test exceptions/errors. No watchlist changes were made.

## Publication verification

- Published public source to https://github.com/mwg7x/UNI on branch `main`.
- Runtime/source commit: `47700e50cdec21e9d29adc27154ae65d55b86148`.
- Initial publication audit: **132 files**, **1,042,715 bytes**, no private
  environment values, credential-pattern matches, large/private asset paths
  or model/data weights. Exact pinned ranker receipt bytes verified in Git index.
- A fresh clone from GitHub retained both receipt hashes, uv.lock and the
  Arabic guide; it contained no `.env`, virtual environment or serving assets.
- Independent clean Windows install/test run:
  [Source and serving checks](https://github.com/mwg7x/UNI/actions/runs/46713042535).
  Consult that run for its remote result; local results are recorded above.
- This follow-up changes handover documentation only. Runtime verification
  applies to the source commit above; no runtime code changed afterward.
