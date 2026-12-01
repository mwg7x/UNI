"""Resolve a named actor to one TMDb person and verify displayed cast credits."""

import re
import time
from datetime import datetime, timezone

import requests

from src.common.config import ROOT
from src.companies.lookup import BASE, _cache_file, _read_cache, _write_cache, get_json

CACHE = ROOT / ".cache/actors"


def person_key(value):
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def lookup_actor(name, token, cache=CACHE):
    """Select one dominant exact-name actor, or report genuine ambiguity."""
    name = name.strip()
    if not name or len(name) > 120:
        raise ValueError("Invalid actor name")
    path = _cache_file(cache, "person_v1", person_key(name))
    cached = _read_cache(path, "person-search-v1")
    if cached is not None:
        return cached
    if not token:
        raise RuntimeError("Actor identity verification needs the local TMDb token")
    with requests.Session() as session:
        session.trust_env = False
        session.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/json"})
        first = get_json(session, "/search/person", {"query": name, "page": 1})
        pages = int(first.get("total_pages", 1))
        if pages > 20:
            raise RuntimeError("Actor search has too many pages for a complete lookup")
        people = list(first.get("results", []))
        for page in range(2, pages + 1):
            people.extend(
                get_json(session, "/search/person", {"query": name, "page": page}).get(
                    "results", []
                )
            )
    exact = [
        person
        for person in people
        if person_key(str(person.get("name", ""))) == person_key(name)
        and person.get("known_for_department") == "Acting"
    ]
    exact.sort(key=lambda person: float(person.get("popularity") or 0), reverse=True)
    if not exact:
        result = {"status": "unknown", "name": name}
    elif len(exact) == 1 or float(exact[0].get("popularity") or 0) >= 5 * max(
        float(exact[1].get("popularity") or 0), 0.01
    ):
        result = {"status": "ready", "name": exact[0]["name"], "person_id": int(exact[0]["id"])}
    else:
        result = {"status": "ambiguous", "name": name}
    result.update(
        {
            "catalog_sha256": "person-search-v1",
            "source": f"{BASE}/search/person",
            "fetched_at": time.time(),
            "fetched_utc": datetime.now(timezone.utc).isoformat(),
        }
    )
    _write_cache(path, result)
    return result


def verify_actor_movies(person_id, movie_ids, links, catalog_sha256, token, cache=CACHE):
    """Require a catalog IMDb match and this exact person in movie cast."""
    if not token:
        raise RuntimeError("Actor identity verification needs the local TMDb token")
    if int(person_id) <= 0 or len(movie_ids) > 20:
        raise ValueError("Invalid actor verification request")
    verified = []
    with requests.Session() as session:
        session.trust_env = False
        session.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/json"})
        for movie_id in movie_ids:
            movie_id = int(movie_id)
            link = links.get(movie_id)
            if link is None:
                continue
            tmdb_id, imdb_id = link
            path = _cache_file(cache, "credited_v1", f"{person_id}:{movie_id}")
            receipt = _read_cache(path, catalog_sha256)
            if (
                receipt is not None
                and receipt.get("tmdb_id") == tmdb_id
                and receipt.get("imdb_id") == imdb_id
                and receipt.get("person_id") == person_id
            ):
                verified.append(movie_id)
                continue
            details = get_json(session, f"/movie/{tmdb_id}")
            expected_imdb = imdb_id if imdb_id.startswith("tt") else f"tt{imdb_id}"
            if (
                details.get("id") != tmdb_id
                or not imdb_id
                or details.get("imdb_id") != expected_imdb
            ):
                continue
            credits = get_json(session, f"/movie/{tmdb_id}/credits")
            if credits.get("id") != tmdb_id or not any(
                int(person.get("id", 0)) == person_id for person in credits.get("cast", [])
            ):
                continue
            verified.append(movie_id)
            _write_cache(
                path,
                {
                    "movie_id": movie_id,
                    "tmdb_id": tmdb_id,
                    "imdb_id": imdb_id,
                    "person_id": person_id,
                    "catalog_sha256": catalog_sha256,
                    "source": f"{BASE}/movie/{tmdb_id}/credits",
                    "fetched_at": time.time(),
                    "fetched_utc": datetime.now(timezone.utc).isoformat(),
                },
            )
    return verified
