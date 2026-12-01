# Ollama laptop setup — 30 November 2026

The user explicitly requested Ollama, overriding the earlier repository rule
against Ollama and authorizing this local provider change.

## Installed runtime

- Project: `C:\Users\MWG\Downloads\UNI-main\UNI-main`.
- HP Victus laptop, about 31.2 GiB RAM, NVIDIA RTX 3050 Laptop GPU with 4 GiB VRAM.
- Python 3.10.19 in project-local `UNI`; dependencies from `pyproject.toml`,
  PyTorch 2.7.1 CPU. Miniconda installation was blocked by automatic review;
  `uv` created a local virtual environment instead.
- Existing Ollama model `qwen3:4b`, ID `359d7dd4bcda`. Ollama reported a
  3.5 GB loaded model, 34% CPU / 66% GPU, context 4096.
- Qwen3-8B through Ollama spilled onto the CPU and was stopped; the user's
  existing 4B model was chosen for this laptop. The separate Hugging Face
  snapshot download was stopped and is not needed by this backend.
- Dataset and selected ranker downloaded from the pinned GitHub release.
  `verify_dataset()` and `verify_ranker()` both returned `True`.
- The source ZIP stored the two ranker evidence JSON files with LF endings,
  but their pinned hashes describe CRLF. Restoring CRLF made both match the
  existing pins exactly; no checksum values or evidence content changed.

## Implementation

`src/llm/ollama.py` sends the existing preference prompt and conversation
context to `http://127.0.0.1:11434/api/chat`, with JSON output, thinking off,
temperature zero, repetition penalty 1.1 and a 192-token output limit.
The API's existing preference validation and movie selection remain active.
No network guard was relaxed. Set `UNI_LLM_BACKEND=ollama` to select this
backend; `OLLAMA_MODEL` defaults to `qwen3:4b`. `Run-Ollama.ps1` sets both.

## Verification

- `UNI\Scripts\python.exe -m pytest -q`: 56 passed, one existing Starlette
  dependency deprecation warning, 146.81 seconds.
- After the final repetition-penalty adjustment, the two Ollama adapter
  tests passed again; Ruff checks passed and all three Python files passed
  the formatting check.
- Both API health and Streamlit health returned ready/OK on ports 8000/8501.
- Streamlit AppTest rendered `src/ui/streamlit_app.py` with no exceptions.
- Live API request: “Give me the top five films in 2024” returned HTTP 200
  in 7.34 seconds, with the four matching catalog films, all released in 2024,
  ordered by IMDb rating, and disclosed that fewer than five were available.
- A subsequent action prompt initially hit Ollama's “token repeat limit
  reached”. A direct reproduction identified repetitive decoding; setting
  repetition penalty 1.1 resolved the observed prompt.
- Final live API request: “Show me three action films under two hours”
  returned three eligible films in 3.58 seconds. “No comedy please” retained
  action and runtime constraints and excluded comedy in 1.58 seconds.

The local services were left running. A Codex browser preview was requested.
TMDb posters and verified actor/company lookups remain unavailable without
the user's private TMDb token. These checks establish observed behavior on
this laptop, not general language accuracy for the replacement model.
