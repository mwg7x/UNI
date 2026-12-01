# Provenance and third-party notices

This publication continues the user-supplied `UNI-main` project. Existing
history/assets refer to [Mos3ad10/UNI](https://github.com/Mos3ad10/UNI).
Publication under Mwg7x does not establish exclusive authorship or grant rights
to third-party assets. No new project-wide license is assigned without evidence
of ownership/permission; public visibility alone is not an open-source license.

The installer preserves upstream URLs and original hash pins. Dataset and model
weights are not redistributed in this Git repository. Prior reports and metrics
are retained as historical evidence.

- MovieLens data: [32M README and usage conditions](https://files.grouplens.org/datasets/movielens/ml-32m-README.html).
- IMDb data: [non-commercial datasets](https://developer.imdb.com/non-commercial-datasets/).
- TMDb: the UI includes its logo and the notice “This product uses the TMDB API
  but is not endorsed or certified by TMDB.” Tokens and cached artwork are excluded.
- Ollama qwen3:4b: installed separately; consult the selected model's license.
- Legacy Qwen3-8B: revision/hash pins are in `src/llm/local_qwen.py`; weights excluded.
- Barlow Condensed: `static/BarlowCondensed-OFL.txt`.
- Python dependencies retain their licenses; versions are in `pyproject.toml`/`uv.lock`.
