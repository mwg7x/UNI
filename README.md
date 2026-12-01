# UNI — Local Movie Discovery

A local movie browser and conversational recommender built with **Streamlit,
FastAPI, Ollama qwen3:4b, TF-IDF and LightGBM**. Browse a verified catalog,
search titles, save films locally and refine recommendations in conversation.
UNI recommends films; it does not stream them.

## Start on Windows

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and
[Ollama](https://ollama.com/download/windows), then run in PowerShell:

```powershell
git clone https://github.com/Mwg7x/UNI.git
cd UNI
uv python install 3.10.19
$env:UV_PROJECT_ENVIRONMENT = 'UNI'
uv sync --locked
ollama pull qwen3:4b
.\UNI\Scripts\python.exe -m scripts.bootstrap_new_pc
powershell -ExecutionPolicy Bypass -File .\Run-Ollama.ps1
```

Open <http://127.0.0.1:8501>. Ollama must be running. Initial setup needs
internet; recommendations use local inference. The launcher checks the
installed model and prints its digest. See [complete setup](SETUP_ON_ANOTHER_PC.md).

## Features

- Poster-led browsing, title search, genre rows, film details and a local saved list.
- English chat and follow-ups: genre, year, runtime, IMDb bounds, ordering and count (1–20).
- Catalog-grounded liked/disliked titles and similar-film requests.
- Optional verified TMDb artwork, actor credits and production-company discovery.
- SHA-256 verification of serving data, selected ranker and ranking receipts.

Copy `.env.example` to `.env` and set your own `TMDB_READ_ACCESS_TOKEN`
for artwork and verified metadata. Basic recommendations work without it.
Backend/model overrides are process environment variables; `.env` only
supplies the optional TMDb token to the metadata service.

## Architecture

```mermaid
flowchart LR
    UI[Streamlit :8501] --> API[FastAPI :8000]
    API --> LLM[Local Ollama :11434]
    LLM --> P[Validated preferences]
    P --> F[Catalog grounding and hard filters]
    F --> R[TF-IDF / popularity / LightGBM]
    R --> UI
    UI --> M[Optional metadata service :8001]
    M --> TMDb
```

Ollama interprets messages; it does not invent movie IDs or select the final
list. Filters run before ranking. New viewers use aggregate popularity;
explicit text uses content ranking; rating history or temporary likes/dislikes
can use LightGBM. Similar-film and catalog-order requests have distinct paths.

The catalog has **87,585 titles**, including non-film records; applicable chat
requests restrict the title kind. **227** estimated runtimes are marked and
cannot satisfy duration limits unless allowed by the viewer. Chat preferences
are temporary; the saved list is `.cache/ui_preview/watchlist.json`.

## Assets and provenance

Git contains code, tests, configuration and evidence. It excludes `.env`,
environments, personal caches, data and model weights. Setup uses the existing
[upstream final-data release](https://github.com/Mos3ad10/UNI/releases/tag/final-dataset-2026-11-30)
and original hash pins. These URLs remain upstream intentionally.
See [DATASET.md](DATASET.md) and [third-party notices](THIRD_PARTY_NOTICES.md).
The legacy Transformers Qwen3-8B backend is explicit opt-in; default setup does
not download its weights. Ollama model tags can change; the release report
records the observed digest, not a guarantee that future pulls are identical.

## Verification and limits

```powershell
.\UNI\Scripts\python.exe -m pytest -q
.\UNI\Scripts\python.exe -m ruff check src scripts tests
.\UNI\Scripts\python.exe -m scripts.bootstrap_new_pc --check-only
```

Integration tests require downloaded data/ranker. Most chat tests use a scripted
parser to isolate filtering from LLM behavior. See [release checks](reports/ollama_release_2026-12-01.md)
for separate live Ollama results.

Historical tuned-ranker metrics on a **reused 1,957-user test cohort**:
Recall@10 **0.082679**, Hit Rate@10 **0.333674**, NDCG@10 **0.075861**.
These are ranking metrics, not overall app accuracy or Ollama language accuracy.
The grid-vs-first-ranker Recall difference's 95% bootstrap interval includes
zero. This release does not retrain or claim a fresh evaluation.

This is a local single-worker app, without accounts, streaming, public-hosting
authentication or multi-user production acceptance. English is the demonstrated
prompt path; broader language quality needs separate evaluation.

## Documentation

- [Arabic project and defense guide](docs/PROJECT_GUIDE_AR.md)
- [New-PC setup](SETUP_ON_ANOTHER_PC.md)
- [Current contract](SPEC.md), [status](STATUS.md), [decisions](DECISIONS.md)
