# Current status

**1 December 2026 release:** The current user selected Ollama qwen3:4b and
authorized stabilization, source publication under Mwg7x/UNI and Arabic
handover. Runtime/setup now default to Ollama. The final local suite passed 78 tests; nine live Ollama cases and a UI-to-API chat passed. Source is published at https://github.com/mwg7x/UNI. Fresh checks and the current
disposition of the five historical live failures are in
[the release report](reports/ollama_release_2026-12-01.md). Older entries below
are historical; their backend/test claims are not current-machine benchmarks.
No ranking weight, dataset choice or historical metric changed.

**Full recommendation test (30 November 2026):** The fresh automated suite
passed 58 tests. A broader live evaluation passed 50 of 55 checks. Five
conversational failures remain: conflicting likes/dislikes, Pixar classified
as a genre, year-3000 grounding dropped, and generic errors for unknown actor
and studio names. Direct ranking/filter tests passed, including independent
SQL checks for eight sorting modes. No fixes to recommendation behavior were
applied during the test. See [full test evidence](reports/recommendation_system_test_evidence.md).

**Cinematic browsing redesign (30 November 2026):** The user selected a
Netflix-inspired browsing homepage with recommendation chat. This copy now
includes a featured film with verified TMDb backdrop/synopsis, real poster
rows, genre and sorting controls, title search, details, and a saved list that
persists locally. TMDb registration is complete and the private token is
configured. API, Streamlit and poster services are running. The full suite
passed 58 tests; real UI search, navigation, list actions and local chat passed.
Desktop and mobile browser checks confirmed loaded artwork and no mobile page
overflow. See [redesign evidence](reports/cinema_redesign_evidence.md).

**Receiving laptop / Ollama (30 November 2026):** At the user's explicit
request, this copy now runs the existing preference prompt through local
Ollama `qwen3:4b`, selected by `Run-Ollama.ps1`. A project-local `UNI`
Python 3.10.19 environment is installed. Dataset and ranker hashes verify;
the two JSON ranker receipts required restoration to their pinned CRLF bytes.
The API and UI are running on localhost ports 8000 and 8501. The suite passed
56 tests; live exact-year, action/runtime and excluded-comedy follow-up
requests passed. No TMDb token was supplied. Earlier statements requiring
the Transformers Qwen backend are superseded for this user's Ollama launch.
See [laptop evidence](reports/ollama_laptop_setup_evidence.md).

**CPU-capable transfer update (30 November 2026):** The new-PC installer now
selects pinned CPU PyTorch when no working NVIDIA driver is detected, and the
local Qwen loader uses the same verified 4-bit Qwen3-8B weights on CPU when
CUDA is unavailable. A small Qwen3 model loaded with the pinned libraries and
generated on CPU; the targeted setup/CPU checks passed (4 tests), and the
full suite passed 54 tests. The full
8B model has not been loaded on CPU because this PC had insufficient free RAM
for a safe trial. The friend's hardware and performance remain unverified.
See [CPU transfer evidence](reports/cpu_transfer_evidence.md).


**New-PC setup update (30 November 2026):** The new guide now uses a Conda
environment named `UNI` on the receiving PC. It installs the pinned Python
and project libraries, obtains the final processed dataset plus the selected
1,128,299-byte ranker from the GitHub dataset Release, and verifies a local
Qwen3-8B copy before downloading the pinned revision from Hugging Face if
needed. The original PC's `subway_rl` environment was not changed. On this
PC, the asset setup reused all three verified local assets; three small-file
bootstrap tests and the full clean-copy suite passed. A real download and
start on another PC remain untested. See
[new-PC setup evidence](reports/new_pc_setup_evidence.md).


**GitHub transfer (30 November 2026):** Source code and the new-PC setup guide
are in `Mos3ad10/UNI`. The public complete-bundle Release has 14 verified
assets: the core archive with the final processed serving data and selected
ranker, 12 Qwen model parts, and a SHA-256 manifest. A separate final-dataset
Release has the eight selected processed data files in a 228,147,200-byte TAR
plus a checksum file. GitHub's archive digest matches the local SHA-256, and
the four required serving Parquet files match `serving_manifest.json`. The
original raw source downloads and owner's private TMDb token were not
uploaded. The new download-and-restore script passed a small end-to-end
simulation; it has not been exercised on another PC with the full 16.6 GB
bundle. See [GitHub transfer evidence](reports/github_transfer_evidence.md).


**Clean copy (29 November 2026):** This is the shareable local app at
`C:\Users\MOS3AD\Documents\MovieRecommender_Friend`. It contains the pinned
Qwen model, selected cascade bundle, selected ranker, active code, tests, and
project evidence, without old model/data trees or the original TMDb token.
This folder passed 50 tests and Ruff checks on the original PC. A separate
personal copy passed live local Qwen/API requests for Pixar films and Tom
Holland without Spider-Man titles. Automatic approval review rejected removal
of the original `D:\UNI PROJECT` folder; it still exists. See
[clean-copy evidence](reports/clean_copy_evidence.md).


**Local runtime:** PASSED in CLI, API and conversation tests. The self-contained
cascade bundle and pinned LightGBM all-ratings weight verify at startup. The
learned ranker remains active in the separate saved-profile API path and for
temporary typed title preferences in chat. The chat
uses no saved profile; it applies prompt filters and catalog ordering, with
aggregate popularity as the no-order, no-title-preference fallback. A named-film
"like" request uses the genre/IMDb similarity path; typed liked/disliked film
titles now use temporary positive/negative signals and the all-ratings ranker.
Other text keeps content ranking. The local
Qwen3-8B snapshot interprets chat messages only and is verified by SHA-256
before lazy loading. No Qwen reranking is active. The original project's
historical suite reported 60 passed. The clean portable copy now has **54
passed, 1 existing dependency warning** after setup and CPU checks; Ruff
lint and formatting pass.

**Tom Holland / Spider-Man correction:** LOCAL QWEN SMOKE PASSED.
“Excluding the Spiderman movies” now filters matching film titles before
ranking, including the “Spider-Man” spelling, and no longer becomes a
similarity query. The title exclusion persists across follow-ups. The screenshot
also exposed false cast matches from other people named Tom Holland; the
separate TMDb metadata helper now resolves the actor's person ID and verifies
it in each displayed film's cast, together with the catalog IMDb ID. A live
repeat returned ten films credited to actor ID 1136406, with no Spider-Man-
titled films or unrelated 1982/documentary results. A Tom Hanks request still
returned *Forrest Gump*, *Toy Story*, and *Saving Private Ryan*. Title
exclusion does not remove other films in which Spider-Man appears, such as
*Avengers*. Verified actor search needs the configured TMDb token and access.
See [phase 2 evidence](reports/phase_2_evidence.md).

**Production-company search:** IMPLEMENTED / LOCAL QWEN SMOKE PASSED.
The separate token-bearing TMDb metadata process resolves an exact company
name, discovers its movie IDs, intersects them with the checksum-verified local
catalog, and verifies IMDb identity and production-company credit for every
displayed film. The serving catalog has TMDb links for 71,293 of 71,317 movie
rows. The company gate combines with year, genre, runtime, IMDb and ordering
limits and carries through follow-ups. Live requests returned three Pixar
films from 2010–2020 in descending IMDb order, and three verified A24 films;
“Warner Bros” asked for a full company name. Requests without a verifiable
company match return no films. The first company lookup needs TMDb access and
may take longer; results and verification receipts expire after seven days.
No weights, training data or historical ranking metrics changed. See
[phase 2 evidence](reports/phase_2_evidence.md).

**Actor search:** IMPLEMENTED / LOCAL QWEN SMOKE PASSED. The verified serving
catalog contains credited cast for 70,483 of 71,317 movie titles. Qwen extracts
an actor name from the viewer's words; the cascade applies an exact,
case-insensitive cast filter before ranking, then the metadata helper checks
the exact actor ID for each displayed film. Year, genre,
runtime and IMDb limits. The actor carries through follow-ups. An absent
credited actor returns no films and says the name is not in our data. Live
Qwen/API checks returned five Tom Hanks films, three Leonardo DiCaprio films
from 2010–2020, and no results for Imaginary Star. Cast credits can be missing
for some catalog films; the app does not guess or fetch new credits.

**Qwen request-analysis labs:** COMPLETE AS AN EXPERIMENT; ADAPTER NOT
PROMOTED. A 99/10/10 synthetic request split, three base prompt comparisons,
and a completed 39-example QLoRA adapter are recorded in
[Qwen lab results](reports/qwen_lab_plan.md). The existing detailed prompt
scored 10/10 on validation and 7/10 on the untouched test; the adapter tied
it on both. The short prompt improved from 1/10 to 5/10 on test after QLoRA.
These are small synthetic parser metrics, not real-user accuracy or ranking
Recall@10. Three test-discovered wording errors received narrow validation
rules and three unit tests. Replaying saved Qwen output passed all 10 known
cases, a regression check rather than a new holdout. The deployed app still
uses the pinned base Qwen and existing cascade; the adapter remains outside
Git. Team member names and human-labeled requests were not supplied.
The local API/UI launched successfully; real Qwen/API checks passed for a
lowest-rated Comedy request in 2020, a film similar to The Matrix, and an
IMDb ceiling of 6. See [phase 2 evidence](reports/phase_2_evidence.md).

**Cascade-only cleanup:** PARTIAL / BLOCKED for physical ignored artifacts.
The old model, training, source, test, configuration and report **code/files
tracked by Git** were removed from the active tree. The attempted recursive
deletion of ignored model/data directories was automatically rejected by
policy, including a narrower named-folder attempt. These old files still
occupy disk but are not imported by the cascade. Details:
[cleanup evidence](reports/cascade_only_cleanup.md).
On 29 November, a renewed user-authorized cleanup was rejected by automatic
approval review for both a workspace-checked bulk removal and a single named
old ranker file. Neither command ran, and no old file was removed. The active
API, UI, and metadata helper were restarted successfully afterward.

**Kept serving data:** `data/processed/course_cascade/d9a9e30261317b95/`
contains the full catalog plus `train.parquet`, `train_feature_events.parquet`,
and `movie_availability.parquet`. It has 87,585 films, zero runtime nulls,
and 227 marked 92-minute estimates.

**Step 2 conversation screen:** IMPLEMENTED / LOCAL SMOKE PASSED. The Streamlit
tester accepts a natural-language request and follow-ups without a saved
profile. User and manual rating controls are removed. Qwen turns
messages into validated filter updates or numbered-film detail requests;
the cascade still chooses and filters every film. A release-year limit is
accepted only when a year/decade appears in the viewer's message; numeric
duration and IMDb limits and estimated-runtime consent are similarly grounded
in the viewer's wording. The real
local smoke checked Action under 120 minutes, then excluded Comedy, then
explained film 2, then switched to content similarity for "more like film 2".
The first Qwen request took 38.07 seconds including verification/loading;
the next three took 1.07, 1.14 and 2.82 seconds in that run. These are sample
latencies, not a benchmark. See [phase 2 evidence](reports/phase_2_evidence.md).

**IMDb range correction:** The viewer's "Rating from 7 to 8" request exposed
a missing upper-bound field. The parser already returned both endpoints;
the schema rejected `imdb_max`. The cascade now applies both inclusive IMDb
bounds, and the chat reply shows the range. See
[phase 2 evidence](reports/phase_2_evidence.md).

**Conversation count and order:** A request for five films previously returned
the fixed ten. The requested 1–20 count now persists across follow-ups. Qwen
selects IMDb, release-year, runtime or popularity order from the message and
context. Unqualified top/least means highest/lowest IMDb in the prompt-only
chat. See [phase 2 evidence](reports/phase_2_evidence.md).

**Exact-year and prompt-only correction:** "In 2024" now sets both year bounds
to 2024. A self-contained new request receives clean Qwen context so an old
Drama filter cannot carry over; an explicit follow-up keeps its context. The
real Streamlit test returned four eligible 2024 films across genres for "top
five films in 2024", explained the shortfall, and then reversed IMDb order on
"now the least five" while keeping 2024. The current serving catalog has only
four eligible films marked 2024. A MovieLens title suffix that conflicts with
the verified catalog year is hidden in display. No saved rating history enters
the chat. See [phase 2 evidence](reports/phase_2_evidence.md).

**Optional film posters:** LIVE PASSED on this computer. The user created a
personal-use TMDb API subscription, and its Read Access Token is stored only in
the Git-ignored `.env`. The separate poster service verified the token, matched
TMDb movie details to catalog IMDb IDs, and returned real JPEGs with source
receipts for all four eligible 2024 films. A real Edge/Streamlit request showed
all four posters and the TMDb attribution, with no UI error. The recommendation
API, Qwen and Streamlit retain loopback-only networking. A missing or mismatched
poster still shows a placeholder; other catalog posters are fetched on demand.
See [phase 2 evidence](reports/phase_2_evidence.md).

**Conversation layout:** The empty screen now centers its heading and inline
prompt instead of leaving the prompt at the bottom of a mostly empty page.
The sidebar and its visible poster-credit section are removed. Posters remain
enabled; the required TMDb logo and notice are available in the small About
popover. The browser showed the updated layout without a UI error. A live
"suggest films like Rambo" query originally returned Rambo films alongside
unrelated titles. The subsequent named-film similarity experiment below
replaced that behavior for exact title matches. See
[phase 2 evidence](reports/phase_2_evidence.md).

**Named-film similarity:** LOCAL TEST PASSED / QUALITY NOT BENCHMARKED. The
chat resolves a named catalog film when asked for films "like" it, excludes
that film, requires at least two shared genres when possible, then scores
genre overlap (0.60), IMDb rating (0.25), and earlier aggregate popularity
(0.15). Live Qwen + API returned 10 genre-matched Rambo suggestions; a
follow-up after 2010 kept the film reference and honored the year limit.
Titanic (1997) resolved correctly and returned Drama/Romance matches. The
Streamlit AppTest rendered the new mode and poster cards with no exception.
Genre tags alone cannot capture story or tone, and no film-similarity ground
truth or Recall@10 result exists for this path. See
[phase 2 evidence](reports/phase_2_evidence.md).

**2020 and Captain America wording:** LIVE PASSED after a correction. "Give me
the top films on 2020" now returns ten films all marked 2020, ordered by
catalog IMDb rating. "Give me a film like Captin America" was corrected by
Qwen in this live run, resolved to *Captain America: The Winter Soldier*
(2014), and returned one film, *The Avengers* (2012). The title resolver uses
earlier aggregate positive counts to choose a clearly more popular series
entry over an obscure exact namesake; an explicit year takes priority. This
observed typo correction is not a general spelling guarantee. See
[phase 2 evidence](reports/phase_2_evidence.md).

**Plain-English title preferences:** LOCAL QWEN/API PASSED. The formerly
failing Friends/Fresh Prince/How I Met Your Mother prompt now yields separate
liked and disliked **series** titles, no inferred Comedy exclusion or word
search, and no recommendations because all three series are absent from the
serving catalog. It says those titles are not in our data. A second live
request liked *The Matrix* and disliked *Titanic*; both catalog films resolved,
the all-ratings ranker returned ten films without the named titles, and a
follow-up added *Inception* while retaining the earlier preferences. These
signals live only in the browser session and are not saved as user ratings.
This is parsing and catalog grounding evidence, not a broad language-quality
benchmark. See [phase 2 evidence](reports/phase_2_evidence.md).

**Measured quality:** On the reused 1,957-user test cohort, Recall@10 rose
from **0.024781** to **0.056365**. Hit Rate@10 rose from 0.122126 to 0.221768;
NDCG@10 from 0.024435 to 0.051414. The test split is previously used,
not a fresh holdout. Named-film similarity and other explicit-text ranking
are not covered by these no-text metrics.

**Candidate audit:** The current top 100 contains 26.69% of available,
unwatched positive test targets on average, and at least one such target for
61.73% of the 1,957 evaluable users. These are the ceilings for a final
ranker restricted to that pool. The top-100 method was frozen on validation;
the result does not change the running app. See
[candidate audit](reports/cascade_candidate_audit.md).

**Qwen reranking probe:** COMPLETE / NOT PROMOTED. The pinned local Qwen3-8B
snapshot passed checksum verification and ran offline on the existing CUDA
environment. On a prespecified 24-user validation sample (21 evaluable),
Qwen had 0 Recall@10 and 0 Hit Rate@10; the paired cascade had 0.023148
Recall@10 and 0.142857 Hit Rate@10. Qwen did not enter the app or run on
the historical test cohort. This is a small prompt-specific result, not a
general verdict on Qwen. See [candidate audit](reports/cascade_candidate_audit.md).

**Step 1, original all-ratings ranker:** PASSED on the reused historical test cohort.
The validation-selected LightGBM 4.6.0 ranker combines the blended and
content top-100 candidate pools. Test Recall@10 improved from **0.056365**
to **0.077755**; Hit Rate@10 from **0.221768** to **0.313235**; NDCG@10
from **0.051414** to **0.071563**, on the same 1,957 users. The original
292,400-byte weight remains local for comparison. See
[step 1 evidence](reports/step_1_quality_evidence.md).

**Grid search tuning:** PASSED / PROMOTED. A 108-configuration grid was
selected using 912 training-user tuning queries, then retrained on all 4,563
training queries. The selected model has 320 trees, learning rate 0.1,
31 leaves, minimum 80 examples per leaf and L2 regularization 5. On the
same 1,957-user reused test cohort, Recall@10 improved from the first ranker's
**0.077755** to **0.082679**, Hit Rate@10 from **0.313235** to **0.333674**,
and NDCG@10 from **0.071563** to **0.075861**. The Recall difference's paired
bootstrap interval narrowly includes zero; the Hit Rate and NDCG intervals
are positive. The tuned 1,128,299-byte weight is local, ignored by Git, and
pinned by SHA-256 in config. Live serving matched seven frozen validation
queries exactly. See [grid search evidence](reports/grid_search_evidence.md).

**Next action:** Continue user testing of the conversational screen, then the separate
final acceptance phase if requested. The historical ranking metrics do not
measure natural-language understanding. Old ignored model/data folders remain
physically present after the blocked deletion attempt. See README and
START_HERE to run.
