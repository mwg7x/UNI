"""Query TMDb through the separate metadata process and cache source receipts."""

import hashlib
import json
import re
import time
from datetime import datetime, timezone

import duckdb
import requests

from src.common.config import ROOT
from src.data.cascade_catalog import catalog_path, serving_bundle

BASE = "https://api.themoviedb.org/3"
CACHE = ROOT / ".cache/companies"
TTL_SECONDS = 7 * 24 * 60 * 60


def name_key(name):
    return re.sub(r"[^a-z0-9]+", " ", name.casefold()).strip()


def suggestion_rank(name):
    key = name_key(name)
    if key.endswith("pictures"):
        group = 0
    elif key.endswith("studios"):
        group = 1
    elif key.endswith("productions") or key.endswith("animation"):
        group = 2
    else:
        group = 3
    return (group, len(key), key)


def catalog_links():
    """Return movie-only IDs from the checksum-verified local serving bundle."""
    directory = serving_bundle()
    manifest = json.loads((directory / "serving_manifest.json").read_text(encoding="utf-8"))
    con = duckdb.connect()
    try:
        rows = con.execute(
            "SELECT movieId, imdbId, coalesce(nullif(resolvedTmdbId, ''), "
            "nullif(tmdbId, '')), tmdbMediaType FROM read_parquet(?) "
            "WHERE titleType='movie'",
            [str(catalog_path())],
        ).fetchall()
    finally:
        con.close()
    links = {
        int(movie_id): (int(tmdb_id), str(imdb_id or ""))
        for movie_id, imdb_id, tmdb_id, media_type in rows
        if tmdb_id and str(tmdb_id).isdigit() and media_type in (None, "movie")
    }
    return links, manifest["files"]["movie_catalog.parquet"]


def get_json(session, path, params=None):
    url = BASE + path
    for attempt in range(4):
        response = session.get(url, params=params, timeout=(5, 20))
        if response.status_code == 429 and attempt < 3:
            delay = min(float(response.headers.get("Retry-After", 2**attempt)), 8)
            time.sleep(max(delay, 0))
            continue
        response.raise_for_status()
        return response.json()
    raise RuntimeError("TMDb request could not complete")


def _cache_file(cache, prefix, key):
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return cache / f"{prefix}_{digest}.json"


def _read_cache(path, catalog_sha256):
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if (
            data.get("catalog_sha256") == catalog_sha256
            and time.time() - data["fetched_at"] < TTL_SECONDS
        ):
            return data
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def _write_cache(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8"
    )
    temporary.replace(path)


def lookup_company(query, links, catalog_sha256, token, cache=CACHE):
    """Resolve an exact company name and intersect all discover pages with our films."""
    query = query.strip()
    if not query or len(query) > 120:
        raise ValueError("Enter a company name of at most 120 characters")
    path = _cache_file(cache, "lookup_v3", name_key(query))
    cached = _read_cache(path, catalog_sha256)
    if cached is not None:
        return cached
    if not token:
        raise RuntimeError("TMDb company lookup needs the local API token")
    with requests.Session() as session:
        session.trust_env = False
        session.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/json"})
        first = get_json(session, "/search/company", {"query": query, "page": 1})
        matches = list(first.get("results", []))
        pages = int(first.get("total_pages", 1))
        if pages > 20:
            raise RuntimeError("Company search has too many pages for a complete lookup")
        for page in range(2, pages + 1):
            matches.extend(
                get_json(session, "/search/company", {"query": query, "page": page}).get(
                    "results", []
                )
            )
        exact = [item for item in matches if name_key(str(item.get("name", ""))) == name_key(query)]
        common = {
            "query": query,
            "catalog_sha256": catalog_sha256,
            "fetched_at": time.time(),
            "fetched_utc": datetime.now(timezone.utc).isoformat(),
            "source": f"{BASE}/search/company",
        }
        if not exact:
            query_phrase = f" {name_key(query)} "
            suggestions = sorted(
                dict.fromkeys(
                    str(item.get("name", ""))
                    for item in matches
                    if query_phrase in f" {name_key(str(item.get('name', '')))} "
                ),
                key=suggestion_rank,
            )[:6]
            result = {
                **common,
                "status": "ambiguous" if suggestions else "unknown",
                "suggestions": suggestions,
            }
        else:
            company_ids = sorted({int(item["id"]) for item in exact})
            company_name = str(exact[0]["name"])
            remote_ids = set()
            for company_id in company_ids:
                params = {"with_companies": company_id, "include_adult": "true", "page": 1}
                first_page = get_json(session, "/discover/movie", params)
                total_pages = int(first_page.get("total_pages", 1))
                if total_pages > 500:
                    raise RuntimeError("This company has too many films for a complete lookup")
                remote_ids.update(int(item["id"]) for item in first_page.get("results", []))
                for page in range(2, total_pages + 1):
                    params["page"] = page
                    payload = get_json(session, "/discover/movie", params)
                    remote_ids.update(int(item["id"]) for item in payload.get("results", []))
            candidate_movie_ids = sorted(
                movie_id for movie_id, (tmdb_id, _) in links.items() if tmdb_id in remote_ids
            )
            result = {
                **common,
                "status": "ready",
                "name": company_name,
                "company_ids": company_ids,
                "candidate_movie_ids": candidate_movie_ids,
                "source": f"{BASE}/discover/movie",
            }
    _write_cache(path, result)
    return result


def verify_movies(company_ids, movie_ids, links, catalog_sha256, token, cache=CACHE):
    """Verify every displayed film's IMDb identity and company credit."""
    if not token:
        raise RuntimeError("TMDb company verification needs the local API token")
    company_ids = {int(value) for value in company_ids}
    if not company_ids or len(company_ids) > 20 or len(movie_ids) > 20:
        raise ValueError("Invalid company verification request")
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
            path = _cache_file(cache, "verified", f"{sorted(company_ids)}:{movie_id}")
            receipt = _read_cache(path, catalog_sha256)
            if (
                receipt is not None
                and receipt.get("tmdb_id") == tmdb_id
                and receipt.get("imdb_id") == imdb_id
                and set(receipt.get("company_ids", [])) == company_ids
            ):
                verified.append(movie_id)
                continue
            details = get_json(session, f"/movie/{tmdb_id}")
            expected_imdb = imdb_id if imdb_id.startswith("tt") else f"tt{imdb_id}"
            actual_companies = {int(item["id"]) for item in details.get("production_companies", [])}
            if (
                details.get("id") != tmdb_id
                or not imdb_id
                or details.get("imdb_id") != expected_imdb
                or not actual_companies.intersection(company_ids)
            ):
                continue
            verified.append(movie_id)
            _write_cache(
                path,
                {
                    "movie_id": movie_id,
                    "tmdb_id": tmdb_id,
                    "imdb_id": imdb_id,
                    "company_ids": sorted(company_ids),
                    "catalog_sha256": catalog_sha256,
                    "source": f"{BASE}/movie/{tmdb_id}",
                    "fetched_at": time.time(),
                    "fetched_utc": datetime.now(timezone.utc).isoformat(),
                },
            )
    return verified
