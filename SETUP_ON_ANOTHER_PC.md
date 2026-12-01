# Windows setup — Ollama qwen3:4b

Current path: Python **3.10.19**, environment **UNI**, local **Ollama qwen3:4b**,
verified original dataset and LightGBM ranker. All app services bind to localhost.

## Install

Install Git, [uv](https://docs.astral.sh/uv/getting-started/installation/)
and [Ollama](https://ollama.com/download/windows). Open PowerShell:

```powershell
git clone https://github.com/Mwg7x/UNI.git
cd UNI
uv python install 3.10.19
$env:UV_PROJECT_ENVIRONMENT = 'UNI'
uv sync --locked
ollama pull qwen3:4b
.\UNI\Scripts\python.exe -m scripts.bootstrap_new_pc
.\UNI\Scripts\python.exe -m scripts.bootstrap_new_pc --check-only
```

`uv.lock` pins transitive packages. CPU PyTorch is used by retained legacy
tests/backend; **Ollama manages its own GPU/CPU inference**. Set
`UV_PROJECT_ENVIRONMENT=UNI` in each new shell before later uv commands.
Recreate the environment on another PC; do not copy `UNI/` between machines.

The model is a multi-gigabyte download. Allow additional disk space for packages,
data and caches. The Ollama tag can change: compare the digest printed by the
launcher with the release report for reproducibility.

Setup restores the approximately 228 MB dataset TAR and 1.1 MB ranker from
the upstream final-data release, validates hashes and reuses verified files.
It refuses to overwrite invalid assets. It does **not** download Qwen3-8B
by default. `--check-only` verifies data/ranker; the launcher checks Ollama.
See [DATASET.md](DATASET.md) for provenance.

## Optional artwork

```powershell
Copy-Item .env.example .env
notepad .env
```

Set your own `TMDB_READ_ACCESS_TOKEN`. Keep `.env` private. Only the separate
metadata service receives the token. Without it, basic recommendations still
work; artwork uses placeholders and verified actor/company lookup is unavailable.

## Run

Start the Ollama application, then:

```powershell
powershell -ExecutionPolicy Bypass -File .\Run-Ollama.ps1
```

Open <http://127.0.0.1:8501>. API: `8000`; UI: `8501`; optional metadata:
`8001`; Ollama: `11434`. Append `--no-open` for headless startup.
Logs/process IDs are in `.cache/ui_preview/`; saved films use `watchlist.json`.

The PowerShell launcher selects Ollama qwen3:4b. Advanced process overrides:

```powershell
$env:UNI_LLM_BACKEND = 'ollama'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\UNI\Scripts\python.exe -m scripts.start_test_ui --no-open
```

`.env` does not configure these overrides. Already-running services retain
their startup environment: stop only this project's processes before changing
backend/model. Do not stop unrelated software to free a port.

## Verify

```powershell
.\UNI\Scripts\python.exe -m pytest -q
.\UNI\Scripts\python.exe -m ruff check src scripts tests
.\UNI\Scripts\python.exe -c "from src.llm.ollama import check_ollama; print(check_ollama())"
```

Try “Show me three action films under two hours”, then “No comedy please”.
Check count, runtime, genres and follow-up retention. First-generation speed
depends on hardware and model load; prior-machine timings are not guarantees.

| Problem | Action |
| --- | --- |
| UNI missing | Repeat uv sync with the environment variable above. |
| Ollama unavailable | Start Ollama and check `ollama list`. |
| Model missing | Run `ollama pull qwen3:4b`. |
| Model exists in another directory | Ollama uses the directory from its server's `OLLAMA_MODELS` environment. Point the server at that directory before `ollama serve`, or pull the model into the active directory. Changing the client's environment does not relocate a running server. |
| Asset checksum mismatch | Preserve the invalid files for diagnosis; restore pinned originals into an empty destination. Never change the pins to accept different files. |
| Port occupied | Identify the owner; stop only the matching app or consistently change config ports. |
| No artwork/actor lookup | Check your private TMDb token and internet; inspect poster logs. |
| Slow/invalid chat | Check `ollama ps`, free memory and rephrase. Model errors are reported without silent fallback. |

## Legacy opt-in only

```powershell
.\UNI\Scripts\python.exe -m scripts.bootstrap_new_pc --backend local_qwen
$env:UNI_LLM_BACKEND = 'local_qwen'
.\UNI\Scripts\python.exe -m scripts.start_test_ui
```

This restores the larger pinned Transformers model. See
[archived instructions](docs/LEGACY_QWEN_SETUP.md); old machine measurements
do not establish current Ollama performance.
