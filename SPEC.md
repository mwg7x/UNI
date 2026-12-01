# Local cascade and ratings ranker contract

## Current runtime amendment — 1 December 2026

The current user explicitly selected **local Ollama qwen3:4b** and authorized
end-to-end stabilization and source publication to Mwg7x/UNI. This amendment
supersedes references below requiring Transformers Qwen3-8B for default chat or
transfer. Ollama only interprets preferences; catalog grounding, exact filters,
the selected LightGBM ranker, dataset and SHA-256 checks remain unchanged.
Default new-PC setup installs/verifies data and ranker without restoring 8B
weights. `--backend local_qwen` retains the legacy optional setup path.
Historical Qwen3-8B parsing evidence below does not establish Ollama 4B quality.
Use the current release report for fresh checks. No cloud inference is used.

The team selected Option C, cleaned the former ALS/FAISS/Qwen service, and
then asked to improve the cascade's ranking. This active contract supersedes
the earlier multi-phase implementation contract. The local app now combines
the Option C filters and candidate generator with a validated LightGBM
all-ratings ranker for requests with prior ratings and no explicit text.

## Runtime

- Use the existing Windows `subway_rl` Python environment.
- Load the self-contained cascade data bundle at
  `data/processed/course_cascade/d9a9e30261317b95/`, selected by
  `data/processed/course_cascade/current.json`, plus the pinned local ranker
  selected by `configs/all_ratings_ranker.yaml`.
- Verify the SHA-256 digests of `movie_catalog.parquet`, `train.parquet`,
  `train_feature_events.parquet`, and `movie_availability.parquet` against
  `serving_manifest.json` before serving.
- Verify the ranker SHA-256, pinned LightGBM version, feature order, and
  validation/test selection receipts before serving. Keep weights and raw
  datasets out of Git.
- Stage one enforces release availability, watched exclusion, and typed
  genre/year/runtime/IMDb constraints, including inclusive minimum and maximum
  IMDb ratings. Stage two forms up to 200 eligible
  candidates from the validated 0.1 content / 0.9 prior positive-popularity
  blend and content-only top 100. The learned final ranker uses positive and
  negative rating history, content, popularity and catalog features to order
  those candidates. It never reintroduces a filtered movie.
- A request without prior ratings keeps the original popularity fallback.
  Explicit non-film text keeps the existing content-only ranking. A request
  for films like a named catalog title may use the Step 2 genre/IMDb
  similarity path described below; the viewer's typed preference drives its
  order. This path has example-based smoke checks, not historical Recall@10
  or Hit Rate@10 evidence.
- The 227 imputed runtimes are 92 minutes, visibly marked. Do not let an
  estimate satisfy a duration limit unless the viewer opts in.
- Run the Streamlit tester through the single-worker localhost FastAPI
  launcher. Do not load an old model or use a cloud service.

## Transfer to a different PC

The original PC continues to use its existing `subway_rl` environment. For a
new Windows PC, the viewer selected an environment named `UNI` with Python
3.10.x and the pinned project dependencies. Use CUDA where available or the
same pinned Qwen3-8B weights with 4-bit CPU inference where it is not. CPU
speed and memory fit must be measured on the receiving PC. The setup verifies the
selected final processed dataset and LightGBM ranker downloaded from GitHub,
then checks for the pinned Qwen3-8B snapshot locally. Only when no verified
local Qwen copy is available may it download revision
`b968826d9c46dd6066d109eabc6255188de91218` from Hugging Face. All serving
and model SHA-256 checks remain required. Hugging Face is a download source,
not an inference service. Do not change the models, data split, or runtime
behavior during transfer. See `SETUP_ON_ANOTHER_PC.md`.

## Step 2: conversational local tester

The Streamlit screen accepts a message and follow-up requests without a saved
viewer profile. It omits user selection and manual rating controls. The pinned
local Qwen3-8B snapshot interprets a message as a small validated preference
patch or a numbered-film details request. A plain-English statement of liked
and disliked titles is kept as separate, temporary browser-session preferences.
Each extracted title must be grounded in the viewer's words and resolved to
the verified serving catalog with the stated film/series kind. If any named
title is absent, the chat says which titles are not in our data and returns no
recommendations; it must not substitute word matches or exclude an inferred
genre. For available titles, the chat passes temporary positive and negative
signals to the existing all-ratings ranker without creating a user or saving
ratings. Its pinned snapshot must pass SHA-256 verification before 4-bit
loading, and model files load only from disk. Qwen does
not select movie IDs or change ranking weights. The cascade enforces all
exact filters and ranks the eligible movies. The chat uses aggregate popularity
when no ordering or title preferences are requested. A named actor request
uses exact, case-insensitive matching against the verified catalog's credited
cast for movie titles; actor names are not inferred from a movie's genre or
title text. If no film credits match the named actor, the chat says so and
returns no recommendations. The actor filter combines with the existing
genre, year, runtime and IMDb limits, and persists across follow-ups.
The separate TMDb metadata helper resolves one specific person and verifies
that person's ID in each displayed film's cast, along with the catalog IMDb
identity. If identity or credits cannot be verified, return no unverified film.
Actor identity search requires the configured local TMDb token and network;
Qwen, the recommendation API and the UI remain loopback-only.
Director/mood text uses the existing content-only path. The selected ratings ranker remains
available in the separate saved-profile API path and for temporary, typed
liked/disliked film preferences in chat. Named-film "like" requests resolve a catalog
title or a clearly more popular series entry, require genre overlap, and order matching films by shared
genres, catalog IMDb rating, and earlier aggregate popularity. They exclude
the reference film and still enforce all explicit filters. Other text remains
content-only. Estimated runtimes do not satisfy duration limits
unless the viewer explicitly allows estimates; they remain visibly marked.
"Rating from 7 to 8" applies an inclusive IMDb range of 7 through 8.
An explicit request to exclude a named film series, such as “excluding the
Spiderman movies,” filters catalog titles matching the named words, including
punctuation variants such as “Spider-Man.” It must not become a similarity
request, a negative rating, or a genre exclusion. The title filter persists
across follow-ups and is applied before ranking. It excludes titles in that
series, not every film in which a character appears.
The conversation carries a requested result count (1–20) and ordering across
follow-ups. Qwen interprets the wording and context into a validated order:
highest or lowest IMDb rating, newest or oldest, shortest or longest, or most
or least popular. Unqualified "top five" means highest IMDb rating and "least
five" means lowest IMDb rating. A singular "a film" request returns one.
Catalog orders apply after the
same availability, watched, and exact-filter gates. The reply names the order.
"In 2024" or "on 2024" requires release year 2024 exactly;
"through 2024" is an upper limit.
A self-contained new request drops older topic filters, while an explicit
follow-up retains them. If fewer films meet the request than the stated count,
the reply says how many were found. The conversation is temporary browser-
session state; starting a new conversation clears it. The interface reports model errors
rather than silently substituting a different language model.

Step 2 acceptance: verify local Qwen parsing on representative requests;
verify follow-up constraints persist, unsupported output is rejected, film
details come from the verified catalog, the requested count and order are
honored, and no filtered film is returned. For actor requests, verify every
returned movie credits the named actor in the local catalog and an absent
actor returns no films.
Verify that an explicit named-series exclusion removes all matching film
titles and that a named actor is identified by person ID before showing films.

Optional Step 2 production-company search: Qwen may extract a company name
copied from the viewer's words. The separate TMDb metadata process resolves an
exact company name, or asks for a fuller name when search results are
ambiguous. It discovers that company's TMDb movie IDs on demand, intersects
them with movie IDs in the checksum-verified local catalog, and verifies each
displayed film's IMDb identity and production-company credit against TMDb movie
details. No movie outside the catalog or without a verified matching credit may
appear. The company gate combines with year, genre, runtime, IMDb and ordering
rules and persists across follow-ups. Source receipts are cached outside Git;
the Qwen, cascade API and Streamlit processes do not contact TMDb. Without a
valid token or complete lookup, company search reports an error rather than
guessing. No model training or historical ranking metric is changed. Keep the
required TMDb logo and notice in the About control when using TMDb metadata.
The historical no-text ranking metrics do not measure language understanding.
Broader prompt quality, latency and final product acceptance remain separate.

Optional Step 2 poster display: when the viewer supplies a TMDb API Read Access
Token in the ignored project `.env`, the launcher starts a separate loopback
poster process. Only that process may contact TMDb; the Qwen, cascade API and
Streamlit processes retain loopback-only networking. Look up each displayed
film by its existing catalog TMDb ID, require the TMDb response to match its
catalog IMDb ID, and cache the poster with a source receipt outside Git. A
missing or mismatched image shows a placeholder. Posters do not affect film
selection, ordering, or evaluation metrics. Show TMDb's approved logo and
required attribution. Without a token, the chat still works with placeholders.

## Ranking acceptance

Acceptance for this ranking improvement: preserve the exact filters and
estimate policy; train from earlier training events with positive and negative
ratings; freeze candidate pool and model on validation before opening test;
verify a paired Recall@10 and Hit Rate@10 gain on the reused test cohort;
verify local serving matches the frozen features; pass tests, lint and local
API smoke. Record the remaining ignored-artifact cleanup limitation.
