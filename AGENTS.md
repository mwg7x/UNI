# Codex instructions for this repository

1. Read `SPEC.md`, `STATUS.md`, and `DECISIONS.md` first. Inspect the repository before changing anything.
2. Work within the current user request. The 1 December 2026 request authorizes end-to-end Ollama stabilization, source publication to Mwg7x/UNI and Arabic handover documentation. Do not retrain or change datasets without a separate request.
3. Treat phase prerequisites, invariant constraints, expected artifacts, acceptance tests, and fallback rules in `SPEC.md` as the contract.
4. Before doing work, compare `STATUS.md` claims against actual files, configuration and prior test results. If they disagree, investigate and mark BLOCKED where appropriate.
5. Do not invent metrics, data, models, checkpoints, or completed functionality. The current authorized backend is local Ollama qwen3:4b; do not use a cloud LLM or silently fall back to another backend.
6. Keep model/dataset weights and raw datasets out of Git. Store pinned revision/provenance. Never silently alter model or dataset choices.
7. At the end of the phase, run relevant tests and update `STATUS.md`, `DECISIONS.md` when decisions changed, and `reports/phase_N_evidence.md` with commands, results, and blockers. Stop and provide a concise handoff.
8. If the user asks to resume or take over, preserve passed work and continue from repository evidence rather than the prior conversation.
9. For setup on another PC, read `SETUP_ON_ANOTHER_PC.md` and `DATASET.md` first. Use the `UNI` Python 3.10 environment, verified final dataset and selected ranker. Ollama manages qwen3:4b separately; the launcher checks the installed model. The legacy `local_qwen` path is explicit opt-in only. Keep `.env` private and report fresh observations from the receiving PC.
