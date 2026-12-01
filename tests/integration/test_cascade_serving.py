"""The retained bundle and real local API must work without legacy models."""

import duckdb
from fastapi.testclient import TestClient

from src.api.app import create_app
from src.api.preview_runtime import PreviewRuntime
from src.data.cascade_catalog import serving_bundle


def test_retained_bundle_has_complete_flagged_runtimes():
    directory = serving_bundle()
    with duckdb.connect() as con:
        rows, missing, estimated, wrong = con.execute(
            "SELECT count(*), count_if(runtimeMinutes IS NULL), count_if(runtimeImputed), "
            "count_if(runtimeImputed AND runtimeMinutes <> 92) FROM read_parquet(?)",
            [str(directory / "movie_catalog.parquet")],
        ).fetchone()
    assert (rows, missing, estimated, wrong) == (87585, 0, 227, 0)


def test_real_api_serves_cascade_and_rejects_removed_modes():
    runtime = PreviewRuntime()
    with TestClient(create_app(runtime)) as client:
        assert runtime.cascade.content_weight_no_text == 0.1
        assert runtime.cascade.content_weight_with_text == 1.0
        assert runtime.cascade.ranker is not None
        assert runtime.cascade.ranker_pool == "selected_content"
        health = client.get("/api/v1/health").json()
        assert health["ready"] and health["cascade_loaded"] and health["ranker_loaded"]
        assert "standard_loaded" not in health and "qwen_loaded" not in health
        result = client.post(
            "/api/v1/recommend",
            json={
                "user_id": 1,
                "timestamp": 1704067200,
                "limit": 10,
                "constraints": {"genres_all": ["Comedy"], "runtime_max": 100},
            },
        )
        assert result.status_code == 200
        movies = result.json()["results"][0]["movies"]
        assert len(movies) == 10
        assert all("Comedy" in m["genres"] and m["runtime_minutes"] <= 100 for m in movies)
        assert all(not m["runtime_imputed"] for m in movies)
        assert all("earlier high and low ratings" in m["explanation"] for m in movies)
        text_result = client.post(
            "/api/v1/recommend",
            json={"user_id": 1, "timestamp": 1704067200, "text": "science fiction"},
        )
        assert text_result.status_code == 200
        assert "content similarity" in text_result.json()["results"][0]["movies"][0]["explanation"]
        removed = client.post(
            "/api/v1/recommend", json={"profile": "qwen", "timestamp": 1704067200}
        )
        assert removed.status_code == 422
