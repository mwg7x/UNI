# Full recommendation-system test — 30 November 2026

The user requested full recommendation testing after the cinematic redesign.
No recommendation logic, prompt, model weight or dataset was changed during
this evaluation.

## Automated suite

`UNI\Scripts\python.exe -m pytest -q --junitxml=<workspace>/work/recommendation-pytest.xml`

58 passed, zero failures/errors/skips, one existing Starlette deprecation
warning, about 131.76 seconds.

## Live checks

55 recorded live checks: **50 passed, 5 failed**. Coverage included pinned
asset hashes, eight ordering modes compared with independent SQL, combined
filters, historical release availability, watched exclusions, selected-ranker
repeatability, validation boundaries, actual Ollama requests, stateful
follow-ups, actor/franchise requests, artwork caching, concurrency and timings.
Median successful conversational service time was 5.51 seconds; maximum was
19.56 seconds in this example set. Five warm direct API calls were measured
separately and exclude language-model generation.

Failures left visible for follow-up:

1. “I liked The Matrix and disliked Titanic. Recommend five films.” returned
   HTTP 422. A direct parser reproduction put Titanic in both preference lists;
   the state validator correctly rejected the contradiction.
2. “Give me the top three Pixar films from 2010 to 2020” returned HTTP 422.
   A direct parser reproduction emitted Pixar as a genre rather than a company;
   validation rejected it.
3. “Recommend five films released in 3000” returned ordinary films. The parser
   supplied the exact year correctly, but the grounding regex recognizes only
   1800–2099 and dropped the constraint. Direct structured API constraints do
   return zero for the same impossible year.
4. An unknown actor request returned a generic HTTP 422 rather than the
   documented explicit no-match response.
5. An unknown studio request had the same generic-error behavior. These two
   cases failed closed and returned no invented credits.

## Limits

This is recorded functional coverage, not a guarantee for every natural-language
wording. The transfer lacks the original held-out evaluation split, so no new
Recall@10, Hit Rate@10, NDCG@10 or satisfaction claim was computed. Historical
ranker quality figures do not measure the replacement Ollama chat model.

The full HTML report, raw results and parser diagnostics are in the Codex
workspace's `outputs/` directory. The app and its services remain running.
