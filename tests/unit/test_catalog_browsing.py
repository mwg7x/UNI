from types import SimpleNamespace

import pytest

from src.api.preview_runtime import PreviewRuntime


def test_search_returns_movie_details_without_model_inference():
    runtime = PreviewRuntime()
    runtime.cascade = SimpleNamespace(
        metadata={
            1: {
                "movieId": 1,
                "title": "Film",
                "displayTitle": "Film",
                "year": 2020,
                "genres": ["Drama"],
                "runtimeMinutes": 90,
                "runtimeImputed": False,
                "imdbRating": 7.5,
            }
        }
    )
    movie = runtime.search("film", 6)[0]
    assert movie["runtime_minutes"] == 90
    assert movie["imdb_rating"] == 7.5
    assert runtime.movie(1) == movie
    with pytest.raises(ValueError):
        runtime.movie(99)
