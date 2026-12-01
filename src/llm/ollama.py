"""Use the local Ollama server to interpret the existing preference prompt."""

import json
import os
from typing import get_args

import requests

from src.api.preview_schemas import GENRES, ORDERING
from src.llm.local_qwen import SYSTEM


def preference_schema():
    """Constrain decoding to supported fields and actual genre names."""
    genres = {"type": "array", "items": {"type": "string", "enum": sorted(GENRES)}}
    nullable_text = {"type": ["string", "null"]}
    titles = {
        "type": "array",
        "items": {
            "type": "object",
            "additionalProperties": False,
            "required": ["title", "kind"],
            "properties": {
                "title": {"type": "string"},
                "kind": {"type": "string", "enum": ["film", "series", "unknown"]},
            },
        },
    }
    constraints = {
        "genres_all": genres,
        "year_min": {"type": ["integer", "null"], "minimum": 0, "maximum": 9999},
        "year_max": {"type": ["integer", "null"], "minimum": 0, "maximum": 9999},
        "runtime_max": {"type": ["integer", "null"], "minimum": 1},
        "imdb_min": {"type": ["number", "null"], "minimum": 0, "maximum": 10},
        "imdb_max": {"type": ["number", "null"], "minimum": 0, "maximum": 10},
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            **constraints,
            "constraints": {
                "type": "object",
                "additionalProperties": False,
                "properties": constraints,
            },
            "intent": {"type": "string", "enum": ["recommend", "explain"]},
            "movie_number": {"type": "integer", "minimum": 1, "maximum": 20},
            "reset": {"type": "boolean"},
            "excluded_genres": genres,
            "excluded_title_terms": {"type": "array", "items": {"type": "string"}},
            "semantic_query": nullable_text,
            "actor_name": nullable_text,
            "company_name": nullable_text,
            "liked_titles": titles,
            "disliked_titles": titles,
            "include_estimated_runtime": {"type": "boolean"},
            "limit": {"type": "integer", "minimum": 1, "maximum": 20},
            "ordering": {"type": "string", "enum": list(get_args(ORDERING))},
        },
    }


OLLAMA_EXAMPLES = """
Examples of exact preference extraction:
User: I liked The Matrix and disliked Titanic. Recommend five films.
JSON: {"reset":true,"liked_titles":[{"title":"The Matrix","kind":"film"}],
"disliked_titles":[{"title":"Titanic","kind":"film"}],"limit":5}
User: Give me the top three Pixar films from 2010 to 2020
JSON: {"reset":true,"company_name":"Pixar","year_min":2010,"year_max":2020,
"ordering":"imdb_highest","limit":3}
Pixar is a production company, never a genre. Copy unknown actor or company
names exactly; catalog/metadata services determine whether they exist.
Never place a title in both liked_titles and disliked_titles unless the viewer
explicitly states both sentiments about that same title.
"""


def check_ollama():
    """Check the local server and selected installed model without downloading anything."""
    model = os.environ.get("OLLAMA_MODEL", "qwen3:4b")
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.get("http://127.0.0.1:11434/api/tags", timeout=(3, 10))
            response.raise_for_status()
            models = response.json()["models"]
        installed = next(item for item in models if item.get("name") == model)
    except StopIteration as error:
        raise RuntimeError(f"Model {model} is not installed. Run: ollama pull {model}") from error
    except (requests.RequestException, KeyError, TypeError, ValueError) as error:
        raise RuntimeError(
            "Ollama is unavailable. Start Ollama, then run the launcher again."
        ) from error
    return {"model": model, "digest": installed.get("digest")}


class OllamaQwen:
    def parse(self, message, state, previous_movies):
        context = {
            "current_preferences": state.model_dump(exclude_none=True),
            "previous_movies": [f"{i}. {title}" for i, title in enumerate(previous_movies, 1)],
            "new_message": message,
        }
        try:
            with requests.Session() as session:
                session.trust_env = False
                response = session.post(
                    "http://127.0.0.1:11434/api/chat",
                    json={
                        "model": os.environ.get("OLLAMA_MODEL", "qwen3:4b"),
                        "messages": [
                            {"role": "system", "content": SYSTEM + OLLAMA_EXAMPLES},
                            {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
                        ],
                        "format": preference_schema(),
                        "think": False,
                        "stream": False,
                        "options": {
                            "temperature": 0,
                            "repeat_penalty": 1.1,
                            "num_predict": 192,
                            "num_ctx": 4096,
                        },
                        "keep_alive": "30m",
                    },
                    timeout=(5, 300),
                )
                response.raise_for_status()
                patch = json.loads(response.json()["message"]["content"])
        except requests.RequestException as error:
            raise RuntimeError(
                "Local Ollama could not complete the request. Check that Ollama is running "
                "and the selected model is installed."
            ) from error
        except (KeyError, TypeError, ValueError) as error:
            raise RuntimeError(
                "Ollama returned an invalid preference response. Try again."
            ) from error
        if not isinstance(patch, dict):
            raise RuntimeError("Ollama returned an invalid preference response. Try again.")
        return patch
