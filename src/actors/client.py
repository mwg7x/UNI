"""Ask the separate local metadata process to verify an actor's identity."""

import requests

from src.common.config import ROOT, APIConfig, load_config

CONFIG = load_config(ROOT / "configs/api.yaml", APIConfig)
BASE = f"http://{CONFIG.host}:{CONFIG.poster_port}"


def lookup_actor(name):
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.get(BASE + "/actor/lookup", params={"q": name}, timeout=(3, 30))
            response.raise_for_status()
            result = response.json()
    except (requests.RequestException, ValueError) as error:
        raise RuntimeError("Actor identity search is unavailable.") from error
    if result.get("status") not in {"ready", "unknown", "ambiguous"}:
        raise RuntimeError("Actor identity search returned an invalid result")
    return result


def verify_movies(person_id, movie_ids):
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.post(
                BASE + "/actor/verify",
                json={"person_id": person_id, "movie_ids": movie_ids},
                timeout=(3, 120),
            )
            response.raise_for_status()
            result = response.json()
    except (requests.RequestException, ValueError) as error:
        raise RuntimeError("Actor credits could not be verified.") from error
    verified = result.get("verified_movie_ids")
    if not isinstance(verified, list) or not all(type(value) is int for value in verified):
        raise RuntimeError("Actor verification returned an invalid result")
    if not set(verified) <= set(movie_ids):
        raise RuntimeError("Actor verification returned an unexpected film")
    return verified
