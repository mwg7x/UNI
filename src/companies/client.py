"""Ask the local metadata process for verified TMDb company information."""

import requests

from src.common.config import ROOT, APIConfig, load_config

CONFIG = load_config(ROOT / "configs/api.yaml", APIConfig)
BASE = f"http://{CONFIG.host}:{CONFIG.poster_port}"


def lookup_company(name):
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.get(BASE + "/company/lookup", params={"q": name}, timeout=(3, 300))
            response.raise_for_status()
            result = response.json()
    except (requests.RequestException, ValueError) as error:
        raise RuntimeError(
            "Company search is unavailable. Restart the local test screen."
        ) from error
    if result.get("status") not in {"ready", "unknown", "ambiguous"}:
        raise RuntimeError("Company search returned an invalid result")
    return result


def verify_movies(company_ids, movie_ids):
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.post(
                BASE + "/company/verify",
                json={"company_ids": company_ids, "movie_ids": movie_ids},
                timeout=(3, 120),
            )
            response.raise_for_status()
            result = response.json()
    except (requests.RequestException, ValueError) as error:
        raise RuntimeError("Company credits could not be verified. Please try again.") from error
    verified = result.get("verified_movie_ids")
    if not isinstance(verified, list) or not all(type(value) is int for value in verified):
        raise RuntimeError("Company verification returned an invalid result")
    if not set(verified) <= set(movie_ids):
        raise RuntimeError("Company verification returned an unexpected film")
    return verified
