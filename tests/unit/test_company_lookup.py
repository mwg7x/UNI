"""Company matches must come from exact TMDb IDs and verified film details."""

from src.companies import lookup


class FakeResponse:
    status_code = 200
    headers = {}

    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


class FakeSession:
    calls = []

    def __init__(self):
        self.headers = {}
        self.trust_env = True

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, dict(params or {})))
        if url.endswith("/search/company"):
            if params["query"] == "Pixar":
                return FakeResponse({"total_pages": 1, "results": [{"id": 3, "name": "Pixar"}]})
            if params["query"] == "A24":
                return FakeResponse(
                    {
                        "total_pages": 1,
                        "results": [{"id": 293354, "name": "A24"}, {"id": 41077, "name": "A24"}],
                    }
                )
            if params["query"] == "Imaginary Studio":
                return FakeResponse(
                    {
                        "total_pages": 1,
                        "results": [
                            {"id": 21, "name": "Imaginary Sights and Sounds Studios"},
                            {"id": 22, "name": "Imagina Studio"},
                        ],
                    }
                )
            return FakeResponse(
                {
                    "total_pages": 1,
                    "results": [
                        {"id": 17, "name": "Warner Bros. Entertainment"},
                        {"id": 174, "name": "Warner Bros. Pictures"},
                    ],
                }
            )
        if url.endswith("/discover/movie"):
            if params["with_companies"] in {293354, 41077}:
                return FakeResponse(
                    {
                        "total_pages": 1,
                        "results": [{"id": 11 if params["with_companies"] == 293354 else 12}],
                    }
                )
            return FakeResponse(
                {"total_pages": 2, "results": [{"id": 11 if params["page"] == 1 else 12}]}
            )
        if url.endswith("/movie/11"):
            return FakeResponse(
                {"id": 11, "imdb_id": "tt0000011", "production_companies": [{"id": 3}]}
            )
        if url.endswith("/movie/12"):
            return FakeResponse(
                {"id": 12, "imdb_id": "tt0000012", "production_companies": [{"id": 99}]}
            )
        raise AssertionError(url)


def test_lookup_intersects_catalog_and_verifies_each_displayed_movie(monkeypatch, tmp_path):
    FakeSession.calls = []
    monkeypatch.setattr(lookup.requests, "Session", FakeSession)
    links = {101: (11, "0000011"), 102: (12, "0000012"), 103: (13, "0000013")}
    result = lookup.lookup_company("Pixar", links, "catalog-hash", "test-token", tmp_path)
    assert result["status"] == "ready"
    assert result["company_ids"] == [3]
    assert result["candidate_movie_ids"] == [101, 102]
    calls = len(FakeSession.calls)
    assert lookup.lookup_company("Pixar", links, "catalog-hash", "test-token", tmp_path) == result
    assert len(FakeSession.calls) == calls

    verified = lookup.verify_movies([3], [101, 102], links, "catalog-hash", "test-token", tmp_path)
    assert verified == [101]
    calls = len(FakeSession.calls)
    assert lookup.verify_movies([3], [101], links, "catalog-hash", "test-token", tmp_path) == [101]
    assert len(FakeSession.calls) == calls


def test_ambiguous_company_does_not_guess_a_studio(monkeypatch, tmp_path):
    FakeSession.calls = []
    monkeypatch.setattr(lookup.requests, "Session", FakeSession)
    result = lookup.lookup_company("Warner Bros", {}, "catalog-hash", "test-token", tmp_path)
    assert result["status"] == "ambiguous"
    assert result["suggestions"][0] == "Warner Bros. Pictures"
    assert not any(url.endswith("/discover/movie") for url, _ in FakeSession.calls)


def test_duplicate_exact_company_names_are_combined(monkeypatch, tmp_path):
    FakeSession.calls = []
    monkeypatch.setattr(lookup.requests, "Session", FakeSession)
    result = lookup.lookup_company(
        "A24", {101: (11, "0000011"), 102: (12, "0000012")}, "catalog-hash", "test-token", tmp_path
    )
    assert result["company_ids"] == [41077, 293354]
    assert result["candidate_movie_ids"] == [101, 102]


def test_fuzzy_search_does_not_invent_a_company_match(monkeypatch, tmp_path):
    monkeypatch.setattr(lookup.requests, "Session", FakeSession)
    result = lookup.lookup_company("Imaginary Studio", {}, "catalog-hash", "test-token", tmp_path)
    assert result["status"] == "unknown"
    assert result["suggestions"] == []
