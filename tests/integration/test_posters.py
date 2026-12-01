"""The optional poster service must verify catalog IDs before caching images."""

from fastapi.testclient import TestClient

from src.posters import service


class FakeResponse:
    def __init__(self, *, payload=None, content=b""):
        self.payload = payload
        self.content = content

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


class FakeSession:
    calls = []
    imdb_id = "tt1262426"

    def __init__(self):
        self.headers = {}

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def get(self, url, timeout):
        self.calls.append(url)
        if "api.themoviedb.org" in url:
            return FakeResponse(
                payload={
                    "id": 402431,
                    "imdb_id": self.imdb_id,
                    "poster_path": "/verified.jpg",
                    "backdrop_path": "/verified-wide.jpg",
                    "overview": "A verified film synopsis.",
                }
            )
        return FakeResponse(content=b"\xff\xd8\xff" + b"poster data")


def test_poster_endpoint_verifies_imdb_and_reuses_local_cache(monkeypatch, tmp_path):
    FakeSession.calls = []
    FakeSession.imdb_id = "tt1262426"
    monkeypatch.setattr(service.requests, "Session", FakeSession)
    app = service.create_app(
        links={198149: ("402431", "1262426", "movie")}, token="test-token", cache=tmp_path
    )
    with TestClient(app) as client:
        assert client.get("/health").json()["ready"] is True
        first = client.get("/poster/198149")
        assert first.status_code == 200
        assert first.headers["content-type"] == "image/jpeg"
        assert first.content.startswith(b"\xff\xd8\xff")
        assert len(FakeSession.calls) == 2
        assert client.get("/poster/198149").status_code == 200
        assert len(FakeSession.calls) == 2
        missing = client.get("/poster/999999")
        assert missing.headers["content-type"].startswith("image/svg+xml")
        assert missing.headers["x-poster-status"] == "unavailable"
    assert (tmp_path / "198149.json").exists()


def test_mismatched_imdb_id_does_not_cache_poster(monkeypatch, tmp_path):
    FakeSession.calls = []
    FakeSession.imdb_id = "tt0000000"
    monkeypatch.setattr(service.requests, "Session", FakeSession)
    app = service.create_app(
        links={198149: ("402431", "1262426", "movie")}, token="test-token", cache=tmp_path
    )
    with TestClient(app) as client:
        response = client.get("/poster/198149")
        assert response.headers["x-poster-status"] == "unavailable"
    assert not (tmp_path / "198149.jpg").exists()
    assert len(FakeSession.calls) == 1


def test_backdrop_and_synopsis_require_verified_identity(monkeypatch, tmp_path):
    FakeSession.calls = []
    FakeSession.imdb_id = "tt1262426"
    monkeypatch.setattr(service.requests, "Session", FakeSession)
    app = service.create_app(
        links={198149: ("402431", "1262426", "movie")}, token="test-token", cache=tmp_path
    )
    with TestClient(app) as client:
        art = client.get("/backdrop/198149")
        assert art.headers["content-type"] == "image/jpeg"
        assert any("/w1280/verified-wide.jpg" in url for url in FakeSession.calls)
        metadata = client.get("/metadata/198149").json()
        assert metadata["overview"] == "A verified film synopsis."
        assert "token" not in metadata
        assert client.get("/metadata/99999").status_code == 404

    FakeSession.imdb_id = "tt0000000"
    app = service.create_app(
        links={2: ("402431", "1262426", "movie")}, token="test-token", cache=tmp_path
    )
    with TestClient(app) as client:
        assert client.get("/metadata/2").status_code == 503
        assert client.get("/backdrop/2").headers["x-poster-status"] == "unavailable"


def test_company_proxy_returns_candidates_and_verified_ids(monkeypatch, tmp_path):
    monkeypatch.setattr(
        service,
        "lookup_company",
        lambda query, links, digest, token: {
            "status": "ready",
            "name": "Pixar",
            "company_ids": [3],
            "candidate_movie_ids": [1],
        },
    )
    monkeypatch.setattr(
        service,
        "verify_movies",
        lambda company_ids, movie_ids, links, digest, token: movie_ids,
    )
    app = service.create_app(
        links={},
        token="test-token",
        cache=tmp_path,
        company_links={1: (11, "tt0000011")},
        catalog_sha256="catalog-hash",
    )
    with TestClient(app) as client:
        lookup = client.get("/company/lookup", params={"q": "Pixar"})
        assert lookup.status_code == 200
        assert lookup.json()["candidate_movie_ids"] == [1]
        verified = client.post("/company/verify", json={"company_ids": [3], "movie_ids": [1]})
        assert verified.status_code == 200
        assert verified.json()["verified_movie_ids"] == [1]
