"""The conversation layer must preserve hard limits and use the tuned cascade."""

import pytest
from fastapi.testclient import TestClient

from src.api.app import create_app
from src.api.chat_service import (
    SIMILARITY_CUE,
    apply_patch,
    ground_hard_limits,
    ground_title_mentions,
    requested_count,
    stated_years,
    title_in_message,
)
from src.api.preview_runtime import PreviewRuntime
from src.api.preview_schemas import ChatState


class ScriptedLanguageModel:
    def __init__(self):
        self.patches = iter(
            [
                {"genres_all": ["Action"], "runtime_max": 120},
                {"excluded_genres": ["Comedy"]},
                {"intent": "explain", "movie_number": 2},
            ]
        )

    def parse(self, message, state, previous_movies):
        return next(self.patches)


def test_chat_followup_preserves_filters_and_explains_verified_movie():
    runtime = PreviewRuntime()
    with TestClient(create_app(runtime)) as client:
        runtime.language_model = ScriptedLanguageModel()
        first = client.post(
            "/api/v1/chat",
            json={"message": "Action under two hours"},
        )
        assert first.status_code == 200, first.text
        original = first.json()
        assert original["mode"] == "popularity"
        assert len(original["movies"]) == 10
        assert all(
            "Action" in m["genres"] and m["runtime_minutes"] <= 120 for m in original["movies"]
        )
        assert all(not m["runtime_imputed"] for m in original["movies"])

        followup = client.post(
            "/api/v1/chat",
            json={
                "message": "No comedy please",
                "state": original["state"],
                "previous_movie_ids": [m["movie_id"] for m in original["movies"]],
            },
        )
        assert followup.status_code == 200, followup.text
        updated = followup.json()
        assert updated["state"]["constraints"]["genres_all"] == ["action"]
        assert updated["state"]["constraints"]["runtime_max"] == 120
        assert updated["state"]["excluded_genres"] == ["comedy"]
        assert all("Comedy" not in m["genres"] for m in updated["movies"])

        details = client.post(
            "/api/v1/chat",
            json={
                "message": "Tell me about film 2",
                "state": updated["state"],
                "previous_movie_ids": [m["movie_id"] for m in updated["movies"]],
            },
        )
        assert details.status_code == 200, details.text
        assert details.json()["mode"] == "movie_details"
        assert updated["movies"][1]["title"] in details.json()["answer"]


def test_chat_actor_search_is_credited_and_persists_across_followup(monkeypatch):
    monkeypatch.setattr(
        "src.api.chat_service.actors.lookup_actor",
        lambda name: {"status": "ready", "name": name, "person_id": 1},
    )
    monkeypatch.setattr(
        "src.api.chat_service.actors.verify_movies", lambda person_id, movie_ids: movie_ids
    )

    class ActorLanguageModel:
        def __init__(self):
            self.patches = iter(
                [
                    {"actor_name": "Tom Hanks", "limit": 3},
                    {"year_min": 2020, "year_max": 2020},
                    {"actor_name": "Imaginary Star"},
                ]
            )

        def parse(self, message, state, previous_movies):
            return next(self.patches)

    runtime = PreviewRuntime()
    with TestClient(create_app(runtime)) as client:
        runtime.language_model = ActorLanguageModel()
        first = client.post("/api/v1/chat", json={"message": "Show me 3 films starring Tom Hanks"})
        assert first.status_code == 200, first.text
        initial = first.json()
        assert initial["state"]["actor_name"] == "Tom Hanks"
        assert len(initial["movies"]) == 3
        assert all(
            runtime.cascade.positions[movie["movie_id"]]
            in runtime.cascade.actor_positions["tom hanks"]
            for movie in initial["movies"]
        )

        followup = client.post(
            "/api/v1/chat",
            json={"message": "Only in 2020", "state": initial["state"]},
        )
        assert followup.status_code == 200, followup.text
        filtered = followup.json()
        assert filtered["state"]["actor_name"] == "Tom Hanks"
        assert filtered["movies"]
        assert all(movie["year"] == 2020 for movie in filtered["movies"])
        assert all(
            runtime.cascade.positions[movie["movie_id"]]
            in runtime.cascade.actor_positions["tom hanks"]
            for movie in filtered["movies"]
        )

        absent = client.post("/api/v1/chat", json={"message": "Films starring Imaginary Star"})
        assert absent.status_code == 200, absent.text
        missing = absent.json()
        assert missing["mode"] == "unavailable_actor"
        assert missing["movies"] == []
        assert "in our data" in missing["answer"]


def test_tom_holland_request_excludes_spiderman_titles_and_keeps_actor(monkeypatch):
    monkeypatch.setattr(
        "src.api.chat_service.actors.lookup_actor",
        lambda name: {"status": "ready", "name": name, "person_id": 1136406},
    )
    monkeypatch.setattr(
        "src.api.chat_service.actors.verify_movies", lambda person_id, movie_ids: movie_ids
    )

    class ActorExclusionLanguageModel:
        def __init__(self):
            self.patches = iter(
                [
                    {
                        "actor_name": "Tom Holland",
                        "semantic_query": "Spiderman",
                        "ordering": "imdb_highest",
                    },
                    {"year_min": 2020},
                ]
            )

        def parse(self, message, state, previous_movies):
            return next(self.patches)

    runtime = PreviewRuntime()
    with TestClient(create_app(runtime)) as client:
        runtime.language_model = ActorExclusionLanguageModel()
        first = client.post(
            "/api/v1/chat",
            json={
                "message": (
                    "I want the top rated movies starring Tom Holland "
                    "excluding the Spiderman movies"
                )
            },
        )
        assert first.status_code == 200, first.text
        result = first.json()
        assert result["state"]["actor_name"] == "Tom Holland"
        assert result["state"]["semantic_query"] is None
        assert result["state"]["excluded_title_terms"] == ["Spiderman"]
        assert result["movies"]
        assert all(
            "spiderman" not in movie["title"].casefold().replace("-", "")
            for movie in result["movies"]
        )
        assert all(
            runtime.cascade.positions[movie["movie_id"]]
            in runtime.cascade.actor_positions["tom holland"]
            for movie in result["movies"]
        )
        assert "similar to" not in result["answer"]

        followup = client.post(
            "/api/v1/chat",
            json={"message": "Only from 2020 onward", "state": result["state"]},
        )
        assert followup.status_code == 200, followup.text
        changed = followup.json()
        assert changed["state"]["excluded_title_terms"] == ["Spiderman"]
        assert all(movie["year"] >= 2020 for movie in changed["movies"])
        assert all(
            "spiderman" not in movie["title"].casefold().replace("-", "")
            for movie in changed["movies"]
        )


def test_company_search_verifies_credits_and_keeps_followup_filters(monkeypatch):
    class CompanyLanguageModel:
        def __init__(self):
            self.patches = iter(
                [
                    {"company_name": "Pixar"},
                    {"year_min": 1995, "year_max": 1995},
                    {"company_name": "Warner Bros"},
                    {"company_name": "Imaginary Studio"},
                ]
            )

        def parse(self, message, state, previous_movies):
            return next(self.patches)

    def fake_lookup(name):
        if name == "Pixar":
            return {
                "status": "ready",
                "name": "Pixar",
                "company_ids": [3],
                "candidate_movie_ids": [1, 2],
            }
        if name == "Warner Bros":
            return {
                "status": "ambiguous",
                "suggestions": ["Warner Bros. Pictures", "Warner Bros. Entertainment"],
            }
        return {"status": "unknown"}

    monkeypatch.setattr("src.api.chat_service.companies.lookup_company", fake_lookup)
    monkeypatch.setattr(
        "src.api.chat_service.companies.verify_movies",
        lambda company_ids, movie_ids: [movie_id for movie_id in movie_ids if movie_id == 1],
    )
    runtime = PreviewRuntime()
    with TestClient(create_app(runtime)) as client:
        runtime.language_model = CompanyLanguageModel()
        first = client.post("/api/v1/chat", json={"message": "Show me 2 Pixar films"})
        assert first.status_code == 200, first.text
        result = first.json()
        assert result["state"]["company_name"] == "Pixar"
        assert [movie["movie_id"] for movie in result["movies"]] == [1]
        assert "Pixar" in result["answer"]

        followup = client.post(
            "/api/v1/chat", json={"message": "Only in 1995", "state": result["state"]}
        )
        assert followup.status_code == 200, followup.text
        assert followup.json()["state"]["company_name"] == "Pixar"
        assert all(movie["year"] == 1995 for movie in followup.json()["movies"])

        ambiguous = client.post("/api/v1/chat", json={"message": "Show me Warner Bros films"})
        assert ambiguous.status_code == 200, ambiguous.text
        assert ambiguous.json()["mode"] == "ambiguous_company"
        assert ambiguous.json()["movies"] == []

        absent = client.post("/api/v1/chat", json={"message": "Show me Imaginary Studio films"})
        assert absent.status_code == 200, absent.text
        assert absent.json()["mode"] == "unavailable_company"
        assert absent.json()["movies"] == []


def test_untrusted_language_output_cannot_add_arbitrary_fields_or_conflicting_genres():
    with pytest.raises(ValueError):
        apply_patch(ChatState(), {"model_path": "other"})
    with pytest.raises(ValueError):
        apply_patch(ChatState(), {"genres_all": ["Action"], "excluded_genres": ["Action"]})
    nested = apply_patch(ChatState(), {"constraints": {"excluded_genres": ["Comedy"]}})
    assert nested.excluded_genres == ["comedy"]


def test_year_limit_requires_a_year_in_the_message():
    spurious = {"constraints": {"year_min": 0, "year_max": 2024, "genres_all": ["Action"]}}
    grounded = ground_hard_limits("Show me action films", spurious)
    assert apply_patch(ChatState(), grounded).constraints.year_max is None
    assert apply_patch(ChatState(), grounded).constraints.genres_all == ["action"]
    allowed = ground_hard_limits("Action films after 2010", {"year_min": 2011})
    assert apply_patch(ChatState(), allowed).constraints.year_min == 2011


def test_exact_year_differs_from_a_range_or_upper_limit():
    assert stated_years("give me the top five drama in 2024") == {
        "year_min": 2024,
        "year_max": 2024,
    }
    assert stated_years("from 2020 to 2024") == {"year_min": 2020, "year_max": 2024}
    assert stated_years("through 2024") == {"year_min": None, "year_max": 2024}
    assert stated_years("after 2020") == {"year_min": 2021, "year_max": None}
    assert stated_years("in the 2020s") == {"year_min": 2020, "year_max": 2029}
    assert stated_years("give me the top films on 2020") == {"year_min": 2020, "year_max": 2020}
    assert stated_years("like 2001: A Space Odyssey") is None
    grounded = ground_hard_limits("give me the top five drama in 2024", {"year_max": 2024})
    state = apply_patch(ChatState(), grounded)
    assert state.constraints.year_min == state.constraints.year_max == 2024


def test_time_rating_and_estimate_consent_require_explicit_words():
    invented = {"runtime_max": 90, "imdb_min": 8, "include_estimated_runtime": True}
    assert ground_hard_limits("Action films", invented) == {}
    explicit = ground_hard_limits(
        "Under two hours with IMDb rating 8; estimated runtimes are okay", invented
    )
    assert explicit == invented
    denied = ground_hard_limits("Do not include estimated runtimes", invented)
    assert "include_estimated_runtime" not in denied


def test_rating_range_followup_uses_both_inclusive_imdb_bounds():
    class RatingRangeLanguageModel:
        def parse(self, message, state, previous_movies):
            return {"constraints": {"imdb_min": 7, "imdb_max": 8}}

    runtime = PreviewRuntime()
    with TestClient(create_app(runtime)) as client:
        runtime.language_model = RatingRangeLanguageModel()
        response = client.post("/api/v1/chat", json={"message": "Rating from 7 to 8"})
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["state"]["constraints"]["imdb_min"] == 7
        assert result["state"]["constraints"]["imdb_max"] == 8
        assert "IMDb ratings from 7 to 8" in result["answer"]
        assert result["movies"]
        assert all(7 <= movie["imdb_rating"] <= 8 for movie in result["movies"])


def test_requested_film_count_is_separate_from_year_and_rating_numbers():
    assert requested_count("show me 5 drama movies from 2020 to 2024 with rating 7 to 10") == 5
    assert requested_count("five films") == 5
    assert requested_count("make it 3") == 3
    assert requested_count("rating from 7 to 10") is None
    assert requested_count("5 star movies") is None
    assert requested_count("give me the top five") == 5
    assert requested_count("give me the least five") == 5
    assert requested_count("give me a film like Captin America") == 1


def test_chat_returns_requested_five_films_then_changes_to_three():
    class DramaLanguageModel:
        def __init__(self):
            self.patches = iter(
                [
                    {
                        "constraints": {
                            "genres_all": ["Drama"],
                            "year_min": 2020,
                            "year_max": 2024,
                            "imdb_min": 7,
                            "imdb_max": 10,
                        }
                    },
                    {},
                ]
            )

        def parse(self, message, state, previous_movies):
            return next(self.patches)

    runtime = PreviewRuntime()
    with TestClient(create_app(runtime)) as client:
        runtime.language_model = DramaLanguageModel()
        first = client.post(
            "/api/v1/chat",
            json={
                "message": "show me 5 drama movies from 2020 to 2024 with rating 7 to 10",
            },
        )
        assert first.status_code == 200, first.text
        result = first.json()
        assert result["state"]["limit"] == 5
        assert len(result["movies"]) == 5
        assert "Here are 5 drama films" in result["answer"]
        assert all(
            "Drama" in movie["genres"]
            and 2020 <= movie["year"] <= 2024
            and 7 <= movie["imdb_rating"] <= 10
            for movie in result["movies"]
        )
        followup = client.post(
            "/api/v1/chat",
            json={"message": "make it 3", "state": result["state"]},
        )
        assert followup.status_code == 200, followup.text
        assert followup.json()["state"]["limit"] == 3
        assert len(followup.json()["movies"]) == 3


def test_chat_distinguishes_top_and_least_imdb_ordering():
    class OrderingLanguageModel:
        def __init__(self):
            self.patches = iter(
                [
                    {"ordering": "imdb_highest"},
                    {"ordering": "imdb_lowest"},
                    {"ordering": "imdb_highest"},
                    {"ordering": "imdb_lowest"},
                ]
            )

        def parse(self, message, state, previous_movies):
            return next(self.patches)

    runtime = PreviewRuntime()
    with TestClient(create_app(runtime)) as client:
        runtime.language_model = OrderingLanguageModel()
        state = {}
        outputs = []
        for message in (
            "give me the top five",
            "give me the least five",
            "highest IMDb rated five films",
            "lowest IMDb rated five films",
        ):
            response = client.post("/api/v1/chat", json={"message": message, "state": state})
            assert response.status_code == 200, response.text
            data = response.json()
            assert len(data["movies"]) == 5
            state = data["state"]
            outputs.append(data)
        assert outputs[0]["mode"] == "imdb_highest"
        assert outputs[1]["mode"] == "imdb_lowest"
        assert [m["movie_id"] for m in outputs[0]["movies"]] != [
            m["movie_id"] for m in outputs[1]["movies"]
        ]
        assert outputs[2]["mode"] == "imdb_highest"
        assert outputs[3]["mode"] == "imdb_lowest"
        assert [m["imdb_rating"] for m in outputs[2]["movies"]] == sorted(
            (m["imdb_rating"] for m in outputs[2]["movies"]), reverse=True
        )
        assert [m["imdb_rating"] for m in outputs[3]["movies"]] == sorted(
            m["imdb_rating"] for m in outputs[3]["movies"]
        )


def test_chat_exact_2024_request_never_returns_older_films():
    class UpperYearLanguageModel:
        def parse(self, message, state, previous_movies):
            return {"constraints": {"genres_all": ["Drama"], "year_max": 2024}}

    runtime = PreviewRuntime()
    with TestClient(create_app(runtime)) as client:
        runtime.language_model = UpperYearLanguageModel()
        response = client.post(
            "/api/v1/chat",
            json={"message": "give me the top five drama in 2024"},
        )
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["state"]["limit"] == 5
        assert result["state"]["constraints"]["year_min"] == 2024
        assert result["state"]["constraints"]["year_max"] == 2024
        assert 1 <= len(result["movies"]) <= 5
        assert all(m["year"] == 2024 and "Drama" in m["genres"] for m in result["movies"])
        for movie in result["movies"]:
            if movie["movie_id"] == 210579:
                assert movie["title"] == "What About Love"
        assert "released in 2024" in result["answer"]
        if len(result["movies"]) < 5:
            assert f"I found {len(result['movies'])} of the 5 requested" in result["answer"]


def test_named_film_similarity_uses_genres_and_rating_then_keeps_followup_limits():
    class RamboLanguageModel:
        def __init__(self):
            self.patches = iter([{"semantic_query": "Rambo"}, {"year_min": 2011}])

        def parse(self, message, state, previous_movies):
            return next(self.patches)

    runtime = PreviewRuntime()
    with TestClient(create_app(runtime)) as client:
        runtime.language_model = RamboLanguageModel()
        first = client.post("/api/v1/chat", json={"message": "suggest films like Rambo"})
        assert first.status_code == 200, first.text
        result = first.json()
        assert result["mode"] == "similar"
        assert result["state"]["similar_to_movie_id"] is not None
        assert len(result["movies"]) == 10
        seed = runtime.cascade.metadata[result["state"]["similar_to_movie_id"]]
        assert seed["displayTitle"].startswith("Rambo")
        first_blood_id = runtime.cascade.resolve_seed_movie("Rambo: First Blood")
        assert runtime.cascade.metadata[first_blood_id]["year"] == 1982
        titanic_id = runtime.cascade.resolve_seed_movie("Titanic (1953)")
        assert runtime.cascade.metadata[titanic_id]["year"] == 1953
        captain_id = runtime.cascade.resolve_seed_movie("Captain America")
        assert runtime.cascade.metadata[captain_id]["title"] == (
            "Captain America: The Winter Soldier (2014)"
        )
        for movie in result["movies"]:
            assert movie["movie_id"] != seed["movieId"]
            assert len(set(movie["genres"]) & set(seed["genres"])) >= 2
        followup = client.post(
            "/api/v1/chat",
            json={
                "message": "now only films after 2010",
                "state": result["state"],
                "previous_movie_ids": [m["movie_id"] for m in result["movies"]],
            },
        )
        assert followup.status_code == 200, followup.text
        updated = followup.json()
        assert updated["mode"] == "similar"
        assert updated["state"]["similar_to_movie_id"] == seed["movieId"]
        assert all(movie["year"] > 2010 for movie in updated["movies"])


def test_similarity_words_do_not_confuse_a_preference_verb_with_comparison():
    assert SIMILARITY_CUE.search("suggest films like Rambo")
    assert SIMILARITY_CUE.search("more like film 2")
    assert not SIMILARITY_CUE.search("I would like to see Titanic")


def test_plain_english_show_preferences_report_missing_series_without_bad_recommendations():
    class ShowLanguageModel:
        def parse(self, message, state, previous_movies):
            return {
                "liked_titles": [
                    {"title": "Friends", "kind": "series"},
                    {"title": "The Fresh Prince of Bel-Air", "kind": "series"},
                ],
                "disliked_titles": [
                    {"title": "How I Met Your Mother", "kind": "series"},
                ],
                "excluded_genres": ["Comedy"],
                "semantic_query": "friends and fresh prince of belair",
            }

    runtime = PreviewRuntime()
    with TestClient(create_app(runtime)) as client:
        runtime.language_model = ShowLanguageModel()
        response = client.post(
            "/api/v1/chat",
            json={
                "message": (
                    "If i liked friends and fresh prince of belair but didnt like "
                    "how i met your mother, what should i watch next"
                )
            },
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["mode"] == "unavailable_titles"
        assert data["movies"] == []
        assert data["state"]["excluded_genres"] == []
        assert data["state"]["semantic_query"] is None
        assert [m["title"] for m in data["state"]["liked_titles"]] == [
            "Friends",
            "The Fresh Prince of Bel-Air",
        ]
        assert "How I Met Your Mother" in data["answer"]
        assert "in our data" in data["answer"]


def test_named_film_likes_and_dislikes_use_temporary_history_only():
    class FilmLanguageModel:
        def parse(self, message, state, previous_movies):
            return {
                "liked_titles": [{"title": "The Matrix", "kind": "film"}],
                "disliked_titles": [{"title": "Titanic", "kind": "film"}],
            }

    runtime = PreviewRuntime()
    with TestClient(create_app(runtime)) as client:
        runtime.language_model = FilmLanguageModel()
        response = client.post(
            "/api/v1/chat",
            json={"message": "I liked The Matrix but disliked Titanic. What should I watch next?"},
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["mode"] == "preferences"
        assert data["movies"]
        source_ids = {
            runtime.cascade.resolve_seed_movie("The Matrix", kind="film"),
            runtime.cascade.resolve_seed_movie("Titanic", kind="film"),
        }
        assert all(movie["movie_id"] not in source_ids for movie in data["movies"])
        assert "high and low ratings" in data["movies"][0]["explanation"]


def test_qwen_cannot_add_an_unmentioned_preference_title():
    with pytest.raises(ValueError, match="not named"):
        ground_title_mentions(
            "I liked The Matrix",
            {"liked_titles": [{"title": "Avatar", "kind": "film"}]},
            ChatState(),
        )
    assert title_in_message("The Fresh Prince of Bel-Air", "fresh prince of belair")
    assert not title_in_message("King", "I was thinking about movies")
    with pytest.raises(ValueError, match="both liked and disliked"):
        apply_patch(
            ChatState(),
            {
                "liked_titles": [{"title": "Titanic", "kind": "film"}],
                "disliked_titles": [{"title": "Titanic", "kind": "film"}],
            },
        )


def test_standalone_prompt_uses_no_saved_profile_or_previous_genre():
    class CatalogLanguageModel:
        def parse(self, message, state, previous_movies):
            assert state.constraints.genres_all == []
            assert previous_movies == []
            return {"ordering": "imdb_highest", "year_max": 2024}

    runtime = PreviewRuntime()
    with TestClient(create_app(runtime)) as client:
        runtime.language_model = CatalogLanguageModel()
        response = client.post(
            "/api/v1/chat",
            json={
                "message": "give me the top five films in 2024",
                "state": {"constraints": {"genres_all": ["Drama"]}, "limit": 3},
            },
        )
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["state"]["constraints"]["genres_all"] == []
        assert result["state"]["constraints"]["year_min"] == 2024
        assert result["state"]["constraints"]["year_max"] == 2024
        assert result["state"]["limit"] == 5
        assert result["mode"] == "imdb_highest"
        assert 1 <= len(result["movies"]) <= 5
        assert all(movie["year"] == 2024 for movie in result["movies"])
        assert any("Drama" not in movie["genres"] for movie in result["movies"])
        assert [m["imdb_rating"] for m in result["movies"]] == sorted(
            (m["imdb_rating"] for m in result["movies"]), reverse=True
        )
        if len(result["movies"]) < 5:
            assert f"I found {len(result['movies'])} of the 5 requested" in result["answer"]
