# Decisions for the active cascade project

## ADR-054: Ollama stabilization and Mwg7x source publication

- **Authorization:** 1 December 2026. The user selected local Ollama qwen3:4b,
  asked to proceed without further questions, publish to Mwg7x and provide
  Arabic explanation/discussion answers.
- **Runtime:** Default to Ollama in runtime and new-PC setup; retain explicit
  `local_qwen` only. Preflight checks the installed model. API reuse requires
  an owned process and matching project/backend/model.
- **Parsing:** Use JSON Schema with actual genre enums and extraction examples.
  Preserve explicit credit cues and four-digit year constraints. Resolve
  duplicate like/dislike assignments only with unambiguous viewer clauses;
  preserve single parsed sentiments and reject unresolved contradictions.
- **Integrity:** Anchor dataset hashes to the source receipt and pin the
  archive digest already in DATASET.md. Preserve all existing asset pins and
  exact ranker receipt bytes.
- **Packaging:** Add uv.lock, CPU PyTorch for retained tests/backend (Ollama
  manages its own GPU), source-only CI and Arabic documentation. Exclude
  credentials, environments, data, weights and personal caches. Preserve
  upstream provenance and archive the old weight-publishing workflow.
- **Scope:** No retraining, new historical metrics, public app hosting or
  data/model redistribution. Fresh checks are in the release report.

## ADR-053: Poster-led browsing with a separate recommendation conversation

- **Authorization:** 30 November 2026. The receiving user requested a
  Netflix-like recommendation interface and chose movie browsing with chat.
- **Selection:** Keep Streamlit and the current local recommendation API.
  Replace the chat-only presentation with Discover, For you and My list;
  show verified TMDb imagery, catalog metadata and synopses; save the local
  watchlist separately from temporary chat state. This supersedes ADR-040's
  layout for this copy. Preserve model selection, ranking and provenance checks.
- **Evidence:** 58 tests passed, including new catalog/artwork checks. Actual
  UI search, details, list actions and chat passed. Desktop/mobile screenshots
  and evidence are in `reports/cinema_redesign_evidence.md`.

## ADR-052: User-selected Ollama backend on the receiving laptop

- **Authorization:** 30 November 2026. The receiving user explicitly said
  “use ollama”, superseding the repository's earlier restriction for this task.
- **Selection:** Add an opt-in local Ollama preference parser using the
  existing prompt, downstream validation, catalog and ranker. Use the
  already installed `qwen3:4b` model on this 4 GiB GPU laptop; the installed
  8B model spilled onto CPU and was too slow for the initial trial.
  `Run-Ollama.ps1` selects this backend and model. Other launch commands
  retain the original backend by default.
- **Evidence and limits:** All 56 tests passed. Real API requests checked
  exact year, count, runtime, genre and follow-up exclusion. A repetition
  penalty of 1.1 resolved an observed Ollama repetition abort. This provider
  and model change does not inherit prior Qwen3-8B language-quality claims.
  See `reports/ollama_laptop_setup_evidence.md`.

## ADR-051: Run the same Qwen weights on a CPU when CUDA is absent

- **Authorization:** 30 November 2026. The viewer wants the project to run on
  a friend's PC that may not have CUDA, while retaining the existing weights.
- **Selection:** Keep the selected dataset, ranker, Qwen3-8B revision, file
  hashes, prompt and recommendation logic. On a PC without working CUDA,
  install PyTorch 2.7.1 from the CPU wheel index and load the same Qwen3-8B
  snapshot with 4-bit bitsandbytes on CPU. Keep the existing CUDA path when
  available. Do not substitute another model or cloud inference.
- **Evidence and limit:** A tiny local Qwen3 model loaded with the pinned
  PyTorch/Transformers/bitsandbytes versions and generated on CPU; four
  targeted transfer tests and the 54-test suite passed. The full 8B CPU run, its memory fit and
  response time must be verified on the friend's PC. See
  `reports/cpu_transfer_evidence.md`.


## ADR-050: `UNI` environment and conditional Qwen download on a new PC

- **Authorization:** 30 November 2026. The viewer asked the receiving agent
  to check a different PC, create an environment named `UNI`, fill missing
  Python/libraries, reuse Qwen if present or download it from Hugging Face,
  and use the final dataset already on GitHub.
- **Selection:** Keep the original PC on `subway_rl`. On another PC, create or
  reuse `UNI` with Python 3.10.x, install the pinned CUDA PyTorch and project
  dependencies, and verify CUDA before downloading large files. Download the
  final processed dataset TAR and separate selected LightGBM ranker asset
  from the GitHub dataset Release. Verify their SHA-256 hashes and serving
  manifest. Search the project path, common local folders, and Hugging Face
  cache for the pinned Qwen3-8B snapshot. Reuse only a hash-verified copy;
  otherwise download revision `b968826d9c46dd6066d109eabc6255188de91218`
  from Hugging Face and verify it before local inference.
- **Reason and limit:** The 1.1 MB ranker asset avoids downloading the full
  16.6 GB bundle just to obtain that weight. No model choice, data split, or
  ranking behavior changes. The download path was simulated with small files,
  the existing-asset path passed on this PC, and the clean-copy suite passed
  53 tests. The `UNI` environment and actual Hugging Face transfer have not
  been exercised on the friend's PC. See `reports/new_pc_setup_evidence.md`.


## ADR-049: GitHub source, complete bundle, and standalone final dataset

- **Authorization:** 29–30 November 2026. The viewer requested the clean
  project on `Mos3ad10/UNI`, then asked for detailed new-PC instructions and
  the final dataset on GitHub. The viewer stated that they have written
  permission to republish the IMDb-derived catalog; that document was not
  supplied for independent review.
- **Selection:** Keep the Git tree source-only. Publish the runnable app as a
  14-asset GitHub Release, with the processed data and selected ranker in a
  core archive and the pinned Qwen weights in verified parts. Publish the
  eight selected processed data files separately as a dataset TAR and
  checksum. Add an agent-facing setup guide and a resumable downloader that
  verifies the Release assets before restoring the app. Keep the private TMDb
  token and original raw source downloads out of GitHub.
- **Evidence and limit:** GitHub reported matching SHA-256 digests for all
  complete-bundle assets and the standalone dataset TAR. The four serving
  Parquet files match their pinned manifest. The downloader passed a local
  small-file integration simulation and a live asset listing. The restored
  16.6 GB bundle has not been tested on a second PC or GPU. See
  `reports/github_transfer_evidence.md`.


## ADR-048: Clean portable copies without legacy artifacts

- **Authorization:** 29 November 2026. The viewer asked for clean copies for
  personal use and a friend, to use the new copy, and to remove the old folder.
- **Selection:** Retain active Qwen3-8B, the selected cascade bundle, selected
  LightGBM ranker and its validation/test receipts, active code, tests and
  evidence. Leave out old ALS, embeddings, training weights, source downloads,
  and caches. Keep the personal TMDb token only in the active personal copy.
  Run the local services from that copy.
- **Limit:** Automatic approval review rejected deletion of the original
  `D:\UNI PROJECT` folder. It remains on disk. The friend copy was tested on
  the original PC but not on the friend's GPU or Python installation.


## ADR-047: Exclude named film series and verify actor identity

- **Authorization:** 29 November 2026. The viewer showed a Tom Holland request
  excluding “Spiderman movies” that still returned *Spider-Man: No Way Home*
  and films credited to other people named Tom Holland.
- **Selection:** Treat an explicit named-series exclusion as a title filter in
  the cascade, persisted in conversation state. Normalize Spider-Man/Spiderman
  spelling and apply the filter before ranking. Clear a Qwen similarity hint
  derived from the excluded title. For actor requests, resolve the exact name
  to one dominant Acting person ID through the separate TMDb metadata process,
  then verify each displayed movie's IMDb identity and cast person ID. Reject
  unverifiable results and draw the next eligible film. Keep positive receipts
  for seven days outside Git. No training or weights change.
- **Limit:** The exclusion matches titles, so an *Avengers* film featuring the
  Spider-Man character may still appear. Actor identity verification requires
  the configured TMDb token and network; ambiguous or unverifiable names
  return no films. TMDb popularity resolves only a clearly dominant exact-name
  actor and does not rank films. Historical ranking metrics do not measure this
  prompt behavior. See `reports/phase_2_evidence.md`.


## ADR-046: Verified production-company search on demand

- **Authorization:** 29 November 2026. The viewer asked to add company search
  after asking which company data the project has.
- **Selection:** Keep Qwen3-8B and the cascade unchanged as models. Let Qwen
  extract a company name grounded in the viewer's words. The existing separate
  TMDb metadata process resolves an exact company name, combines duplicate
  exact-name IDs, discovers its movie IDs on demand, and intersects them with
  the verified local catalog. Require matching IMDb ID and a credited
  production-company ID in TMDb movie details for each displayed film. Ask for
  a fuller name when a broad query has plausible matches; return no films for
  an absent company or incomplete verification. Keep a seven-day source cache
  outside Git and retain the TMDb About attribution.
- **Reason and limit:** On-demand lookup avoids fetching details for every
  catalog movie when the viewer may search only a few companies. TMDb links
  cover 71,293 of 71,317 movie rows. Broad names such as “Warner Bros” need
  clarification, and company search requires the local TMDb token and network.
  It is a verified filter, not a newly trained recommender. Live Pixar and A24
  checks and 56 project tests passed. See `reports/phase_2_evidence.md`.


## ADR-045: Exact credited-cast search for actor requests

- **Authorization:** 28 November 2026. The viewer asked to add search by an
  actor's name while keeping recommendations grounded in the project's data.
- **Selection:** Qwen extracts a name copied from the viewer's message. The
  cascade resolves it against local credited cast names and requires an exact,
  case-insensitive cast match on movie titles before ranking. Keep all other
  typed filters and follow-up state. If no movie credits match, return no films
  with an explicit “in our data” answer. No web lookup or new model is used.
- **Evidence and limit:** The serving catalog has cast for 70,483 of 71,317
  movie titles. Live Qwen/API examples returned five credited Tom Hanks films,
  three credited Leonardo DiCaprio films within 2010–2020, and no films for
  Imaginary Star. The final full suite passed 47 tests and Ruff checks. Cast is
  incomplete for 834 movie titles, and name matching
  does not disambiguate different people with the same credited name. See
  `reports/phase_2_evidence.md`.


## ADR-044: Qwen request-analysis lab experiment and guarded parser

- **Authorization:** 28 November 2026. The viewer supplied a seven-lab course
  rubric and asked for Qwen to analyze ordinary user requests.
- **Selection:** Keep the pinned local Qwen3-8B with the existing detailed
  prompt in the app. Train and retain a separate QLoRA request-parser adapter
  as course evidence, but do not promote it without a validation improvement.
  Add narrow request validation for an IMDb ceiling, genres inferred from a
  named similarity film, and a ranked request for films of a stated genre.
- **Evidence:** On a 10-request synthetic validation split, both the current
  prompt and adapter with that prompt scored 10/10 exact. On the untouched
  synthetic test, both scored 7/10; the step-checklist prompt scored 9/10.
  The adapter improved a short prompt from 1/10 to 5/10 on test, but that did
  not beat the deployed prompt. Replaying the saved outputs after the three
  narrow guards passed 10/10 known cases; it is a regression check, not a new
  holdout. The full suite passed 43 tests and Ruff checks. See
  `reports/qwen_lab_plan.md` and `reports/phase_2_evidence.md`.
- **Consequence:** The cascade and base weights stay selected, the adapter
  remains outside Git, and no real-user language-accuracy claim is made from
  the small synthetic set. A larger human-labeled set is needed to revisit
  adapter or checklist promotion.

## ADR-043: Grounded plain-English likes and dislikes in local chat

- **Authorization:** 24 November 2026. After a failed three-show prompt, the
  viewer asked Qwen to understand ordinary English and specified: use only
  our data; if a title is absent, say it is not in our data.
- **Selection:** Ask the pinned local Qwen to extract separate liked and
  disliked title mentions and identify each as film or series. Validate that
  every title came from the viewer's words, resolve it against the verified
  serving catalog with the stated kind, and stop with a clear missing-title
  answer if any cannot be resolved. A disliked title must not silently become
  an excluded genre. For catalog films, convert the temporary likes/dislikes
  to symmetric 5/1 internal signals and run the already selected all-ratings
  ranker; exclude the named works from the result. Do not create a saved user,
  write ratings, retrain weights, or use a network LLM.
- **Evidence and limit:** The real Qwen/API run parsed the Friends/Fresh
  Prince/How I Met Your Mother sentence as two likes and one dislike, then
  correctly returned no recommendations because those series are absent.
  A real film prompt used *The Matrix* as a like and *Titanic* as a dislike;
  a follow-up kept both and added *Inception*. The suite passed 40 tests.
  This is an observed set of prompts, not general natural-language accuracy
  evidence. See `reports/phase_2_evidence.md`.

## ADR-042: Exact year wording, singular count and popular film reference

- **Authorization:** 22 November 2026. The viewer asked whether "top films on
  2020" and "a film like Captin America" work in the live chat.
- **Observed gaps:** The first phrase meant 2020 onward; the second corrected
  the spelling but chose the obscure *Captain America* (1944) and returned ten
  films despite the singular request.
- **Selection:** Treat "on 2020" as exact 2020 and "a film/movie" as one result.
  For a named-film reference, use earlier aggregate positive counts to prefer
  a series entry over an exact namesake only when the series entry has at
  least 100 positive events and ten times the exact title's count. An explicit
  year selects that version. Show the full selected reference title in the
  answer. Keep the same genre/IMDb similarity score and all exact filters.
- **Evidence and limit:** The live Qwen/API test returned only 2020 films for
  the first phrase and one *Avengers* film using *Captain America: The Winter
  Soldier* (2014) as the second phrase's reference. The observed correction
  of "Captin" is not a guarantee for every misspelling. See
  `reports/phase_2_evidence.md`.

## ADR-041: Named-film genre and ratings similarity trial

- **Authorization:** 22 November 2026. The viewer suggested using genre and
  ratings for requests such as "suggest films like Rambo", then asked to test
  that approach.
- **Selection:** For a "like" request whose Qwen semantic query resolves to
  an exact catalog title, choose that film as the reference (the popular
  series override and year selection were added in ADR-042). Exclude the
  reference film, require two shared genres when
  the reference has at least two, and rank with 0.60 genre overlap, 0.25
  catalog IMDb rating and 0.15 earlier aggregate positive-rating popularity.
  Apply exact user filters first. Preserve the reference across follow-ups.
  Other text retains the original content path; no weights are retrained.
- **Evidence and limit:** The real Qwen/API/Streamlit path passed the Rambo
  request and a post-2010 follow-up; focused examples for The Matrix and
  Titanic were inspected. This is a local user-facing trial, not a measured
  film-similarity improvement. Genre labels can still admit films with a
  different plot or tone. See `reports/phase_2_evidence.md`.

## ADR-040: Focused conversation layout and poster attribution

- **Authorization:** 22 November 2026. The viewer showed the mostly empty
  welcome page and sidebar, requested their removal, and explicitly clarified
  that film posters must stay.
- **Selection:** Center the welcome heading and inline prompt until the first
  message, then use the normal conversation layout. Remove the sidebar and
  visible poster-credit block. Keep the poster service and display TMDb's
  required logo and notice in an About popover. Keep New conversation in the
  conversation toolbar.
- **Scope:** This changes presentation only. No model, search ranking, catalog,
  poster source, or weight changes. A live "suggest films like Rambo" check
  still returned unrelated titles as well as Rambo films; its film similarity
  quality is not established. See `reports/phase_2_evidence.md`.

## ADR-039: Optional verified film posters in the conversation tester

- **Authorization:** 21 November 2026. The viewer asked to add film posters,
  then explicitly asked for the change in the VS Code project. The viewer
  created a personal-use TMDb API subscription and authorized its declaration.
- **Selection:** Keep Qwen, the cascade API, and Streamlit under the existing
  loopback guard. Start a separate, local poster process only when the ignored
  `.env` holds a token. It contacts the official TMDb API and image CDN on
  demand, using existing catalog TMDb IDs. Require matching IMDb IDs before
  saving a poster; otherwise display a placeholder. Store posters and source
  receipts under ignored `.cache/posters/`.
- **Scope:** No ranking, model, weight, or catalog changes. Display the
  approved TMDb logo and its required notice. The token stays in Git-ignored
  `.env`; live lookup and Edge UI display passed for all four eligible 2024
  films. See `reports/phase_2_evidence.md`.

## ADR-038: Prompt-only conversational recommendations and exact years

- **Authorization:** 21 November 2026. The viewer showed "in 2024" admitting
  older films, then clarified that chat recommendations should use only the
  typed request and no saved profile or inherited category on a new request.
- **Selection:** Remove saved-profile selection and rating-history use from
  `/api/v1/chat` and Streamlit. Keep the verified catalog and Qwen parser.
  A new self-contained request clears earlier topic filters; an explicit
  follow-up retains them. Unqualified "top" and "least" order by highest or
  lowest IMDb rating. With no requested order, use earlier aggregate positive
  rating counts. The learned ranker remains in the separate saved-profile API
  and is no longer claimed as chat quality.
- **Exact year:** For "in 2024", set both year bounds to 2024 even if Qwen
  emits only an upper bound. Distinguish year ranges and before/after wording.
  Rank only eligible films. If fewer than the requested count exist, state the
  actual count; the current serving catalog has four eligible 2024 films.
  Display the verified catalog year rather than an obsolete year suffix in
  a source title when they conflict. See `reports/phase_2_evidence.md`.

## ADR-036: Conversational result count and contextual ordering

- **Current scope:** The personal top/least interpretation below was
  superseded for the chat by ADR-038. The count and catalog-order support
  remain; the learned personal ranker stays in the separate saved-profile API.
- **Authorization:** 21 November 2026. The viewer showed a request for five
  films returning ten, then asked Qwen to understand differences such as
  "top five" and "least five" in general conversation.
- **Selection:** Carry a validated result count of 1–20 and ordering in chat
  state. Qwen interprets the whole message and prior state into personal,
  IMDb, release-year, runtime or popularity ordering. An explicit numeric or
  written count in the message is checked separately so year and rating
  numbers cannot become the result count. Keep the selected ranker as the
  default best-personal-match path; use its ascending scores only for "least
  recommended" within the validated candidate pool. Other orders sort the
  eligible catalog after the same hard gates.
- **Disclosure:** The response states the actual number returned and ordering
  used. "Least recommended" is relative to the generated candidate pool, not
  a claim about the whole catalog. The historical Recall@10 and Hit Rate@10
  describe only the default best-match path. No model retraining or weight
  change. See `reports/phase_2_evidence.md`.

## ADR-035: Inclusive IMDb rating ranges in conversation

- **Authorization:** 21 November 2026. The viewer showed that "Rating from 7
  to 8" produced a generic chat error.
- **Cause and fix:** The local Qwen parser produced `imdb_min=7` and
  `imdb_max=8`, but the validated chat schema accepted only the minimum.
  Add an inclusive maximum to the shared constraint schema and cascade
  availability gate. Accept it in the language patch only when the viewer
  explicitly mentions a rating, and show both endpoints in the reply.
- **Scope:** Keep the selected ranker, model weights, candidate pool and
  existing filters. Accept known preference fields inside or outside Qwen's
  `constraints` object, then apply the same strict field validation. A range
  with a minimum above its maximum is rejected.
  See `reports/phase_2_evidence.md`.

## ADR-034: Local conversation over the selected cascade

- **Later change:** ADR-038 removed saved-profile use from the chat. The
  profile-specific behavior below remains only in the separate recommendation
  API and command-line path.
- **Authorization:** 21 November 2026. The user asked to use the best tuned
  parameters from step 1 and implement step 2 of the final-product roadmap.
- **Selection:** Keep the pinned LightGBM 320-tree ranker and existing cascade.
  Use the previously selected, local Qwen3-8B snapshot only to interpret chat
  messages into validated preference updates or numbered-film details. Verify
  its revision `b968826d9c46dd6066d109eabc6255188de91218` and file SHA-256
  values before loading. No 4B fallback, Ollama, cloud service, or model
  retraining. No change to the negative-rating features or ranked candidate
  pool.
- **Guards:** The cascade remains the sole film selector, enforces exact
  constraints, and excludes watched titles. Reject unsupported language-model
  output. Do not accept an inferred numeric year, duration or IMDb limit
  without corresponding words in the viewer's message. Keep estimated
  runtimes out of duration limits until the viewer explicitly allows them.
  A saved profile with no ratings is rejected.
- **Interface:** Remove New user and manual rating controls. Keep conversation
  state only in the Streamlit session, with clear reset/profile switching.
  Genre-only requests retain the tuned ranker; semantic text uses the existing
  content-only ranking. The historical no-text Recall and Hit Rate cannot be
  claimed for the conversational path. See `reports/phase_2_evidence.md`.

## ADR-033: Grid-search the LightGBM ranker settings

- **Authorization:** 21 November 2026. The user requested grid search for
  optimal parameters of the current rating-based ranker.
- **Search:** Hold the candidate pool and feature schema fixed. Split the
  4,563 training queries by deterministic seed into 3,651 fitting and 912
  tuning queries. Fit 36 combinations of learning rate, leaf count, minimum
  leaf examples and L2 regularization; evaluate each at 80, 160 and 320
  trees, for 108 settings. Select highest tuning Recall@10, with NDCG@10
  and fewer trees breaking ties. Do not use validation or test for the grid.
- **Selection:** The best tested setting is 320 trees, learning rate 0.1,
  31 leaves, minimum 80 examples per leaf, L2 regularization 5. Retrain on
  all 4,563 training queries. It improved validation Recall@10 from
  0.094576 to 0.097297 and Hit Rate@10 from 0.334194 to 0.347107.
- **Test and decision:** On the previously used 1,957-user test cohort,
  Recall@10 rose from 0.077755 to 0.082679, Hit Rate@10 from 0.313235 to
  0.333674 and NDCG@10 from 0.071563 to 0.075861. Promote the tuned
  local weight and pin its SHA-256 plus validation/test receipts. A 2,000-draw
  paired bootstrap interval for the Recall difference includes zero by a
  small margin; the Hit Rate and NDCG intervals are above zero. This is the
  best setting **within the tested grid**, not a global optimum or a fresh
  untouched test result. See `reports/grid_search_evidence.md`.

## ADR-032: Promote the all-ratings LightGBM ranker

- **Authorization:** 21 November 2026. After the three-step final-product
  roadmap, the user asked to continue. Work is limited to step 1,
  recommendation quality.
- **Training:** Use only the earlier 70% of each sampled user's main-training
  history at the query time. Exclude all 2,048 evaluation-cohort users from
  the ranker training sample. Later training ratings supply positive (at least
  4), explicit-negative (at most 2) and neutral labels. Signed genre and
  separate positive/negative content features retain low-rating information.
- **Selection:** Freeze LightGBM 4.6.0 LambdaRank and choose the candidate
  source union on validation. The blended top 100 plus content top 100 won
  with Recall@10 0.094576, Hit Rate@10 0.334194 and NDCG@10 0.087589 on
  1,936 evaluable users; the cascade had 0.071767, 0.236054 and 0.062823.
- **Test and promotion:** On the previously used 1,957-user test cohort,
  Recall@10 rose from 0.056365 to 0.077755, Hit Rate@10 from 0.221768 to
  0.313235 and NDCG@10 from 0.051414 to 0.071563. Promote this ranker for
  no-text requests with prior ratings. Keep exact filters, new-viewer
  popularity and explicit-text content ranking. The historical test is a
  reproducible comparison, not a fresh holdout.
- **Serving:** Pin the local ignored weight, LightGBM version, feature order,
  selected pool and evidence hashes. Fail startup on a mismatch. The app
  still uses no cloud resource or old ALS/FAISS/Qwen service. See
  `reports/step_1_quality_evidence.md`.

## ADR-031: Frozen top-100 pool for a local reranking challenger

- **Authorization:** 19 November 2026. After the cascade quality results, the
  user asked to measure the candidate ceiling and test Qwen as a possible
  final ranker if the ceiling supports it.
- **Selection:** Compare the existing blended top 100 against content-only,
  popularity-only and fixed-size unions on the chronological validation
  cohort. The blended top 100 had the highest Recall among methods capped at
  100 candidates: 0.289784 on 1,936 evaluable users. Freeze this pool before
  reopening the historical test cohort.
- **Test audit:** On 1,957 evaluable users, the existing top 10 has
  Recall 0.056365 and Hit Rate 0.221768. Its top 100 has candidate Recall
  0.266949 and candidate Hit Rate 0.617271. The top-100 values are ceilings
  for a reranker on that fixed pool, not achieved top-10 accuracy.
- **Scope:** Run the retained local Qwen3-8B only as an isolated validation
  challenger. The app continues to serve the cascade. Promotion requires
  paired evidence that top-10 quality improves and a separate implementation
  decision. See `reports/cascade_candidate_audit.md`.
- **Challenger result:** On a prespecified 24-user validation sample with 21
  evaluable users, the cascade achieved Recall@10 0.023148 and Hit Rate@10
  0.142857; Qwen achieved zero for both. The candidate pool held a positive
  for eight users, but Qwen ranked none into its top ten. Median local
  generation time was 12.75 seconds, with a 188.11-second outlier. Do not
  promote this Qwen reranker. The result applies to this prompt and small
  validation sample only; no Qwen test-cohort run was made.

## ADR-030: Validation-selected cascade ranking blend

- **Authorization:** 19 November 2026. After reviewing the original 2.48%
  Recall@10, the user asked to improve the cascade now.
- **Selection:** On the same fixed 2,048-user chronological validation cohort,
  test content weights 0, .1, .25, .5, .75 and 1 against the complement of
  time-valid positive-training popularity. Select the highest Recall@10 among
  weights above zero, with NDCG@10 as a tie-break. The selected content
  weight is **0.1**; explicit text requests retain pure content ranking.
- **Result:** Validation Recall@10 rises from .030002 to .071767 on 1,936
  evaluable users. The fixed test cohort has 1,957 evaluable users; Recall@10
  rises from .024781 to .056365, Hit Rate@10 from .122126 to .221768,
  and NDCG@10 from .024435 to .051414. The previous test split had been
  used before, so this is a reproducible comparison, not a fresh holdout.
- **Scope:** The cascade's hard filters, runtime estimates, dataset and
  selected model family remain unchanged. No old model weights or cloud
  service are used. See `reports/cascade_quality.md`.

## ADR-029: Cascade-only cleanup

- **Authorization:** 19 November 2026. The user asked to delete old models,
  training and files except the cascade, then clarified to remove original
  downloads and historical code/reports as well.
- **Choice:** Retain the Option C TF-IDF cascade, its local tester, the four
  serving Parquet files, the small launch/config modules, current tests and
  cascade provenance. Remove earlier ALS/FAISS/Qwen/neural source and training
  scripts, old configurations and historical reports from the active tree.
- **Data:** The serving bundle preserves only the movie catalog, main-training
  rating history, prior positive events, and release availability needed for
  cascade behavior. The original snapshot and split manifests are identified
  by SHA-256 in the bundle manifest.
- **Constraint:** Automated deletion of ignored model/data directories was
  rejected by the execution policy. Those physical artifacts remain pending
  manual removal; the code no longer loads them. See
  `reports/cascade_only_cleanup.md`.
- **Consequence:** The old model comparison and experimental Qwen modes no
  longer work in the active app. A future conversational product would need
  a separately selected and verified language component.

## ADR-027: Selected course cascade

The cascade filters by availability, watched IDs and exact requirements,
then ranks survivors by TF-IDF cosine content similarity. Ratings shape a
signed profile when supplied. The full catalog mean of observed runtimes is
91.973763 minutes, rounded to 92 for 227 missing values; every estimate is
flagged. The previously measured retrospective Recall@10 was 0.024781 on
1,957 evaluable users. No accuracy improvement is claimed.
