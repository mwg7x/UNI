"""Loopback poster proxy using catalog TMDb IDs and an optional TMDb token."""

import json
import os
import re
from datetime import datetime, timezone

import duckdb
import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from src.actors.verification import lookup_actor, verify_actor_movies
from src.common.config import ROOT
from src.companies.lookup import catalog_links as company_catalog_links
from src.companies.lookup import lookup_company, verify_movies
from src.data.cascade_catalog import catalog_path

CACHE = ROOT / ".cache/posters"
POSTER_PATH = re.compile(r"^/[A-Za-z0-9_-]+\.(?:jpg|jpeg)$", re.I)
MAX_IMAGE_BYTES = 2_000_000
PLACEHOLDER = (
    b'<svg xmlns="http://www.w3.org/2000/svg" width="68" height="102">'
    b'<rect width="68" height="102" rx="5" fill="#eee8da"/>'
    b'<text x="34" y="49" text-anchor="middle" fill="#716c60" '
    b'font-family="sans-serif" font-size="10">No verified</text>'
    b'<text x="34" y="63" text-anchor="middle" fill="#716c60" '
    b'font-family="sans-serif" font-size="10">poster</text></svg>'
)


def unavailable():
    return Response(
        PLACEHOLDER,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=300", "X-Poster-Status": "unavailable"},
    )


def catalog_links():
    """Read only IDs from the checksum-verified serving catalog."""
    con = duckdb.connect()
    try:
        rows = con.execute(
            "SELECT movieId, imdbId, coalesce(nullif(resolvedTmdbId, ''), "
            "nullif(tmdbId, '')), tmdbMediaType FROM read_parquet(?)",
            [str(catalog_path())],
        ).fetchall()
    finally:
        con.close()
    links = {}
    for movie_id, imdb_id, tmdb_id, media_type in rows:
        if tmdb_id and str(tmdb_id).isdigit() and media_type in (None, "movie", "tv"):
            links[movie_id] = (str(tmdb_id), str(imdb_id or ""), media_type or "movie")
    return links


def verify_token(token):
    """Fail startup clearly if the saved credential cannot read the TMDb API."""
    if not token:
        raise RuntimeError("TMDb poster token is missing")
    try:
        with requests.Session() as session:
            response = session.get(
                "https://api.themoviedb.org/3/movie/11",
                headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
                timeout=(5, 15),
            )
            response.raise_for_status()
            if response.json().get("id") != 11:
                raise RuntimeError("TMDb token validation returned an unexpected film")
    except (requests.RequestException, ValueError) as error:
        raise RuntimeError("TMDb poster token could not be verified") from error


def fetch_poster(movie_id, link, token, cache=CACHE, *, image_kind="poster"):
    """Fetch a poster only when TMDb confirms the catalog's IMDb identity."""
    tmdb_id, imdb_id, media_type = link
    if not token:
        raise ValueError("TMDb token is missing")
    cache.mkdir(parents=True, exist_ok=True)
    suffix = "" if image_kind == "poster" else "-backdrop"
    image_file = cache / f"{movie_id}{suffix}.jpg"
    receipt_file = cache / f"{movie_id}{suffix}.json"
    if image_file.is_file() and receipt_file.is_file():
        try:
            receipt = json.loads(receipt_file.read_text(encoding="utf-8"))
            if receipt.get("tmdb_id") == tmdb_id and receipt.get("imdb_id") == imdb_id:
                return image_file
        except (OSError, ValueError):
            pass

    with requests.Session() as session:
        session.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/json"})
        details = session.get(
            f"https://api.themoviedb.org/3/{media_type}/{tmdb_id}", timeout=(5, 15)
        )
        details.raise_for_status()
        payload = details.json()
        if payload.get("id") != int(tmdb_id):
            raise ValueError("TMDb returned a different ID")
        if media_type == "tv":
            external = session.get(
                f"https://api.themoviedb.org/3/tv/{tmdb_id}/external_ids", timeout=(5, 15)
            )
            external.raise_for_status()
            returned_imdb = external.json().get("imdb_id")
        else:
            returned_imdb = payload.get("imdb_id")
        expected_imdb = imdb_id if imdb_id.startswith("tt") else f"tt{imdb_id}"
        if imdb_id and returned_imdb != expected_imdb:
            raise ValueError("TMDb IMDb ID does not match the catalog")
        path = payload.get(f"{image_kind}_path")
        if not isinstance(path, str) or not POSTER_PATH.fullmatch(path):
            raise ValueError("TMDb has no usable poster for this film")
        size = "w342" if image_kind == "poster" else "w1280"
        image = session.get(f"https://image.tmdb.org/t/p/{size}{path}", timeout=(5, 20))
        image.raise_for_status()
        body = image.content
        if not body or len(body) > MAX_IMAGE_BYTES or not body.startswith(b"\xff\xd8\xff"):
            raise ValueError("TMDb did not return a valid small JPEG poster")

    temporary = cache / f"{movie_id}{suffix}.tmp"
    temporary.write_bytes(body)
    temporary.replace(image_file)
    receipt = {
        "movie_id": movie_id,
        "tmdb_id": tmdb_id,
        "imdb_id": imdb_id,
        "tmdb_imdb_id": returned_imdb,
        "source": f"https://www.themoviedb.org/{media_type}/{tmdb_id}",
        "poster_path": path,
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
    }
    receipt_file.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return image_file


def fetch_metadata(movie_id, link, token, cache=CACHE):
    """Return a synopsis only after checking TMDb and IMDb identity."""
    tmdb_id, imdb_id, media_type = link
    path = cache / f"{movie_id}-metadata.json"
    if path.is_file():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved.get("tmdb_id") == tmdb_id and saved.get("imdb_id") == imdb_id:
            return saved
    with requests.Session() as session:
        session.headers.update({"Authorization": f"Bearer {token}"})
        response = session.get(
            f"https://api.themoviedb.org/3/{media_type}/{tmdb_id}", timeout=(5, 15)
        )
        response.raise_for_status()
        payload = response.json()
        returned_imdb = payload.get("imdb_id")
        if media_type == "tv":
            external = session.get(
                f"https://api.themoviedb.org/3/tv/{tmdb_id}/external_ids", timeout=(5, 15)
            )
            external.raise_for_status()
            returned_imdb = external.json().get("imdb_id")
        expected = imdb_id if imdb_id.startswith("tt") else f"tt{imdb_id}"
        if payload.get("id") != int(tmdb_id) or (imdb_id and returned_imdb != expected):
            raise ValueError("TMDb identity does not match the catalog")
    data = {
        "tmdb_id": tmdb_id,
        "imdb_id": imdb_id,
        "overview": payload.get("overview") or "",
        "tagline": payload.get("tagline") or "",
    }
    cache.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return data


class CompanyVerification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company_ids: list[int] = Field(min_length=1, max_length=20)
    movie_ids: list[int] = Field(max_length=20)


class ActorVerification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    person_id: int = Field(gt=0)
    movie_ids: list[int] = Field(max_length=20)


def create_app(links=None, token=None, cache=CACHE, company_links=None, catalog_sha256=None):
    app = FastAPI(title="Local poster display", docs_url=None, redoc_url=None)
    app.state.links = links if links is not None else catalog_links()
    app.state.token = token if token is not None else os.environ.get("TMDB_READ_ACCESS_TOKEN", "")
    app.state.company_links = company_links
    app.state.catalog_sha256 = catalog_sha256

    def company_catalog():
        if app.state.company_links is None:
            app.state.company_links, app.state.catalog_sha256 = company_catalog_links()
        return app.state.company_links, app.state.catalog_sha256

    @app.get("/health")
    def health():
        return {"app": "movie-poster-preview", "ready": bool(app.state.token)}

    @app.get("/poster/{movie_id}")
    def poster(movie_id: int):
        if movie_id not in app.state.links:
            return unavailable()
        try:
            path = fetch_poster(movie_id, app.state.links[movie_id], app.state.token, cache)
        except (requests.RequestException, ValueError, OSError):
            return unavailable()
        return FileResponse(
            path,
            media_type="image/jpeg",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @app.get("/backdrop/{movie_id}")
    def backdrop(movie_id: int):
        if movie_id not in app.state.links:
            return unavailable()
        try:
            path = fetch_poster(
                movie_id,
                app.state.links[movie_id],
                app.state.token,
                cache,
                image_kind="backdrop",
            )
        except (requests.RequestException, ValueError, OSError):
            return unavailable()
        return FileResponse(
            path, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"}
        )

    @app.get("/metadata/{movie_id}")
    def metadata(movie_id: int):
        if movie_id not in app.state.links:
            raise HTTPException(404, "Film is not in the catalog")
        try:
            data = fetch_metadata(movie_id, app.state.links[movie_id], app.state.token, cache)
            return {"overview": data["overview"], "tagline": data["tagline"]}
        except (requests.RequestException, ValueError, OSError) as error:
            raise HTTPException(503, "Film details are temporarily unavailable") from error

    @app.get("/company/lookup")
    def company_lookup(q: str = Query(min_length=1, max_length=120)):
        try:
            movie_links, digest = company_catalog()
            return lookup_company(q, movie_links, digest, app.state.token)
        except (requests.RequestException, ValueError, RuntimeError, OSError) as error:
            raise HTTPException(
                503, "Company data could not be verified. Please try again."
            ) from error

    @app.post("/company/verify")
    def company_verify(payload: CompanyVerification):
        try:
            movie_links, digest = company_catalog()
            verified = verify_movies(
                payload.company_ids, payload.movie_ids, movie_links, digest, app.state.token
            )
            return {"verified_movie_ids": verified}
        except (requests.RequestException, ValueError, RuntimeError, OSError) as error:
            raise HTTPException(
                503, "Company credits could not be verified. Please try again."
            ) from error

    @app.get("/actor/lookup")
    def actor_lookup(q: str = Query(min_length=1, max_length=120)):
        try:
            return lookup_actor(q, app.state.token)
        except (requests.RequestException, ValueError, RuntimeError, OSError) as error:
            raise HTTPException(503, "Actor identity could not be verified.") from error

    @app.post("/actor/verify")
    def actor_verify(payload: ActorVerification):
        try:
            movie_links, digest = company_catalog()
            verified = verify_actor_movies(
                payload.person_id, payload.movie_ids, movie_links, digest, app.state.token
            )
            return {"verified_movie_ids": verified}
        except (requests.RequestException, ValueError, RuntimeError, OSError) as error:
            raise HTTPException(503, "Actor credits could not be verified.") from error

    return app
