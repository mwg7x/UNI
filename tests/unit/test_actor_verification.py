"""Actor name collisions must not create false film credits."""

from src.actors import verification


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
        self.calls.append(url)
        if url.endswith("/search/person"):
            return FakeResponse(
                {
                    "total_pages": 1,
                    "results": [
                        {
                            "id": 1136406,
                            "name": "Tom Holland",
                            "known_for_department": "Acting",
                            "popularity": 15,
                        },
                        {
                            "id": 64796,
                            "name": "Tom Holland",
                            "known_for_department": "Directing",
                            "popularity": 2,
                        },
                        {
                            "id": 1277187,
                            "name": "Tom Holland",
                            "known_for_department": "Acting",
                            "popularity": 1,
                        },
                    ],
                }
            )
        if url.endswith("/movie/11"):
            return FakeResponse({"id": 11, "imdb_id": "tt0000011"})
        if url.endswith("/movie/12"):
            return FakeResponse({"id": 12, "imdb_id": "tt0000012"})
        if url.endswith("/movie/11/credits"):
            return FakeResponse({"id": 11, "cast": [{"id": 1136406}]})
        if url.endswith("/movie/12/credits"):
            return FakeResponse({"id": 12, "cast": [{"id": 1277187}]})
        raise AssertionError(url)


def test_actor_person_id_and_cast_are_verified(monkeypatch, tmp_path):
    FakeSession.calls = []
    monkeypatch.setattr(verification.requests, "Session", FakeSession)
    person = verification.lookup_actor("Tom Holland", "test-token", tmp_path)
    assert person["status"] == "ready"
    assert person["person_id"] == 1136406
    links = {101: (11, "0000011"), 102: (12, "0000012")}
    assert verification.verify_actor_movies(
        1136406, [101, 102], links, "catalog-hash", "test-token", tmp_path
    ) == [101]
    calls = len(FakeSession.calls)
    assert verification.lookup_actor("Tom Holland", "test-token", tmp_path) == person
    assert verification.verify_actor_movies(
        1136406, [101], links, "catalog-hash", "test-token", tmp_path
    ) == [101]
    assert len(FakeSession.calls) == calls
