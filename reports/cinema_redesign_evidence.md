# Cinematic movie discovery — 30 November 2026

## Scope and authorization

The user requested a Netflix-like movie recommendation frontend with real
film imagery and selected browsing with recommendation chat as the primary
experience. This supersedes the older chat-only layout decision for this copy.

## Delivered behavior

- Dark UNI movie interface with a real Matrix backdrop, verified TMDb synopsis,
  self-hosted Barlow Condensed type, red primary actions and responsive poster rows.
- Discover, For you and My list navigation; title search; genre selection;
  popularity, IMDb and release-year sorting; movie detail views and related films.
- Saved films persist on this computer in ignored `.cache/ui_preview/watchlist.json`.
- Existing local Ollama chat retains hard-filter validation and conversation
  state; poster grids present its actual returned results.
- Separate poster service provides identity-checked posters, backdrops and
  synopses. Missing or mismatched artwork does not substitute a different film.
- TMDb access was configured privately after the user completed registration.
  No credentials are included in this report or source control.
- The catalog, selected LightGBM ranker and recommendation weights were retained.
  Browse rails describe catalog popularity, not live trending or model confidence.

## Checks

- Full suite: `UNI\Scripts\python.exe -m pytest -q` — **58 passed**, one existing
  FastAPI/Starlette test-client deprecation warning, 142.26 seconds.
- New tests failed before implementation, then passed: complete catalog search
  cards; backdrop and synopsis verification; rejection of mismatched IMDb IDs.
- Ruff checks passed on all changed Python files; formatting checks passed.
- Streamlit AppTest against the running services: no exceptions; title search,
  navigation clearing search, film details, save/remove list round trip and
  actual local chat request all passed. The chat returned three Action films
  under 120 minutes for the tested request.
- Browser checks at 1528px desktop and 390px mobile: real poster images loaded,
  Barlow font loaded, mobile document width equaled viewport width (390px).
  Mobile film rows scroll horizontally within their own area.
- TMDb service health ready; Matrix poster and wide backdrop returned image/jpeg.
- API ready, cascade/ranker loaded, loopback network guard retained.
- Detector ran once; its body-font warning was resolved. The display font is
  sourced from Google Fonts, with its OFL license stored alongside the font.

Visual evidence: `.impeccable/review/desktop.png`, `desktop-rows.png`,
`mobile.png` and `mobile-rows.png`. These are actual viewport captures of
Streamlit's internal scrolling surface.

## Runtime

Start with `Run-Ollama.ps1`. App: `http://127.0.0.1:8501`;
recommendation API: port 8000; verified artwork service: port 8001.
All three services were left running. UNI recommends films; it does not stream them.
