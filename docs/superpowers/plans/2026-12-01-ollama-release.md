# Ollama release implementation plan

> Execute inline with superpowers:executing-plans. The user explicitly requested proceeding without further design questions.

**Goal:** Make the existing UNI application reproducible with local Ollama qwen3:4b, publish source to Mwg7x/UNI, and provide an Arabic defense guide.

**Architecture:** Keep Streamlit, the loopback FastAPI service, verified data and LightGBM ranking. Ollama only parses preferences; validated catalog logic selects films. TMDb remains a separate optional metadata process.

**Tech stack:** Windows, Python 3.10, Streamlit, FastAPI, DuckDB, scikit-learn, LightGBM, Ollama.

**Contract:** Existing SPEC.md with the user's 1 December 2026 Ollama override. Preserve dataset, ranker, hard filters and all checksum pins.

## Work

- [x] Add regression tests for the default Ollama backend, unknown backend errors, and new-PC setup without downloading Qwen3-8B.
- [x] Make Ollama the default, verify its installed model before launch, and retain explicit legacy local_qwen support.
- [x] Update setup, README, current contract, ignore rules and CI. Preserve provenance and upstream release download URLs.
- [x] Run the complete tests, lint, verified asset checks, real chat/follow-up checks and Streamlit rendering.
- [x] Prepare Arabic architecture, algorithm, metrics, demo and question/answer documentation from code and evidence.
- [x] Audit the exact Git files for secrets and large/private assets; create and push Mwg7x/UNI; verify the remote commit.

## Review focus

- Missing Ollama/model: actionable error with no silent backend fallback.
- Clone on a new PC: no unnecessary 8B model download.
- Explicit backend typo: fail rather than loading an unintended model.
- Source-only clone: document required dataset download and exclude local caches/secrets.
- Historical evaluation: distinguish ranking evidence from current Ollama language quality.
