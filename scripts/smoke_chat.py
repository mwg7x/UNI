"""Exercise the real offline Qwen parser and verified cascade without a browser."""

import json

from src.api.preview_runtime import PreviewRuntime
from src.api.preview_schemas import ChatRequest


def main():
    runtime = PreviewRuntime()
    runtime.initialize()
    try:
        state, previous = {}, []
        for message in (
            "Show me action films under two hours",
            "No comedy please",
            "Tell me about film 2",
            "More like film 2",
        ):
            result = runtime.chat(
                ChatRequest(
                    message=message,
                    state=state,
                    previous_movie_ids=previous,
                )
            )
            state = result.state
            if result.movies:
                previous = [m.movie_id for m in result.movies]
            if message in ("Show me action films under two hours", "No comedy please"):
                assert len(result.movies) == 10
                assert all("Action" in m.genres and m.runtime_minutes <= 120 for m in result.movies)
                assert all(not m.runtime_imputed for m in result.movies)
            if message == "No comedy please":
                assert all("Comedy" not in m.genres for m in result.movies)
            if message == "Tell me about film 2":
                assert result.mode == "movie_details" and not result.movies
            if message == "More like film 2":
                assert result.mode == "content" and len(result.movies) == 10
            print(
                json.dumps(
                    {
                        "message": message,
                        "mode": result.mode,
                        "movies": len(result.movies),
                        "state": state.model_dump(exclude_none=True),
                        "answer": result.answer,
                        "seconds": round(result.seconds, 2),
                    }
                ),
                flush=True,
            )
        range_result = runtime.chat(ChatRequest(message="Rating from 7 to 8"))
        assert range_result.mode == "popularity" and range_result.movies
        assert range_result.state.constraints.imdb_min == 7
        assert range_result.state.constraints.imdb_max == 8
        assert all(7 <= m.imdb_rating <= 8 for m in range_result.movies)
        print(
            json.dumps(
                {
                    "message": "Rating from 7 to 8",
                    "mode": range_result.mode,
                    "movies": len(range_result.movies),
                    "state": range_result.state.model_dump(exclude_none=True),
                    "answer": range_result.answer,
                    "seconds": round(range_result.seconds, 2),
                }
            ),
            flush=True,
        )
        for message, expected_mode in (
            ("show me 5 drama movies from 2020 to 2024 with rating 7 to 10", "popularity"),
            ("give me the top five", "imdb_highest"),
            ("give me the least five", "imdb_lowest"),
            ("show me the five highest IMDb rated films", "imdb_highest"),
            ("show me the five lowest IMDb rated films", "imdb_lowest"),
            ("show me five newest films", "newest"),
        ):
            result = runtime.chat(ChatRequest(message=message))
            assert result.mode == expected_mode, (message, result.mode)
            assert len(result.movies) == 5, (message, len(result.movies))
            print(
                json.dumps(
                    {
                        "message": message,
                        "mode": result.mode,
                        "movies": len(result.movies),
                        "answer": result.answer,
                        "seconds": round(result.seconds, 2),
                    }
                ),
                flush=True,
            )
    finally:
        runtime.close()


if __name__ == "__main__":
    main()
