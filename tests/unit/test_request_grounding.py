"""Exact request wording must override unsupported parser inferences."""

import pytest

from src.api.chat_service import (
    explicit_title_exclusions,
    ground_hard_limits,
    ground_title_mentions,
    starts_new_request,
)
from src.api.preview_schemas import ChatState
from src.recommenders.course_cascade import title_has_term


@pytest.mark.parametrize("year", [1700, 2100, 3000, 9999])
def test_explicit_year_outside_twentieth_century_is_not_dropped(year):
    patch = ground_hard_limits(f"Recommend five films released in {year}", {})
    assert patch["year_min"] == year
    assert patch["year_max"] == year


def test_explicit_dislike_overrides_parser_putting_title_in_both_lists():
    patch = ground_title_mentions(
        "I liked The Matrix and disliked Titanic. Recommend five films.",
        {
            "liked_titles": [
                {"title": "The Matrix", "kind": "film"},
                {"title": "Titanic", "kind": "film"},
            ],
            "disliked_titles": [{"title": "Titanic", "kind": "film"}],
        },
        ChatState(),
    )
    assert [item["title"] for item in patch["liked_titles"]] == ["The Matrix"]
    assert [item["title"] for item in patch["disliked_titles"]] == ["Titanic"]


@pytest.mark.parametrize(
    "message",
    [
        "I never liked Titanic. Recommend five films.",
        "I did not really like Titanic. Recommend five films.",
        "I can hardly say I liked Titanic. Recommend five films.",
    ],
)
def test_negated_likes_never_become_positive_preferences(message):
    patch = ground_title_mentions(
        message,
        {"disliked_titles": [{"title": "Titanic", "kind": "film"}]},
        ChatState(),
    )
    assert not patch.get("liked_titles")
    assert patch["disliked_titles"][0]["title"] == "Titanic"


@pytest.mark.parametrize(
    "message,key,name",
    [
        ("Show me films starring Zzznonexistent Actor", "actor_name", "Zzznonexistent Actor"),
        (
            "Show me films produced by Zzznonexistent Studio",
            "company_name",
            "Zzznonexistent Studio",
        ),
        ("Films starring Tom Hanks after 2010 under two hours", "actor_name", "Tom Hanks"),
    ],
)
def test_explicit_credit_cue_is_preserved_when_parser_omits_it(message, key, name):
    patch = ground_hard_limits(message, {})
    assert patch[key] == name


def test_least_comedy_is_genre_inclusion_not_exclusion():
    message = "Give me the least three comedy films on 2020"
    patch = ground_hard_limits(message, {"excluded_genres": ["Comedy"], "ordering": "imdb_lowest"})
    patch = ground_title_mentions(message, patch, ChatState())
    assert patch["genres_all"] == ["Comedy"]
    assert patch["excluded_genres"] == []
    assert patch["limit"] == 3
    assert patch["ordering"] == "imdb_lowest"


def test_similar_title_does_not_infer_genre():
    message = "Suggest one movie like The Matrix"
    patch = ground_hard_limits(
        message,
        {"semantic_query": "The Matrix", "genres_all": ["Sci-Fi", "Action"]},
    )
    patch = ground_title_mentions(message, patch, ChatState())
    assert patch["semantic_query"] == "The Matrix"
    assert patch["genres_all"] == []


def test_nothing_above_imdb_is_a_ceiling():
    patch = ground_hard_limits("Nothing above an IMDb 6", {"imdb_min": 6})
    assert "imdb_min" not in patch
    assert patch["imdb_max"] == 6


def test_actor_name_must_come_from_the_viewer():
    with pytest.raises(ValueError, match="actor not named"):
        ground_title_mentions(
            "Show films starring Tom Hanks", {"actor_name": "Brad Pitt"}, ChatState()
        )


def test_standalone_actor_request_clears_old_filters():
    assert starts_new_request("Films starring Tom Hanks")
    assert starts_new_request("Movies with Leonardo DiCaprio")
    assert not starts_new_request("Now films with Tom Hanks")


def test_company_name_must_come_from_the_viewer():
    with pytest.raises(ValueError, match="company not named"):
        ground_title_mentions(
            "Show me Pixar films", {"company_name": "Marvel Studios"}, ChatState()
        )


def test_unqualified_top_company_request_uses_imdb_order():
    patch = ground_hard_limits("Give me the top three Pixar films", {"company_name": "Pixar"})
    assert patch["ordering"] == "imdb_highest"
    assert patch["limit"] == 3


def test_named_franchise_exclusion_is_not_similarity_or_dislike():
    message = "I want the top rated movies starring Tom Holland excluding the Spiderman movies"
    patch = ground_hard_limits(
        message,
        {
            "actor_name": "Tom Holland",
            "semantic_query": "Spiderman",
            "disliked_titles": [{"title": "Spiderman", "kind": "film"}],
            "ordering": "imdb_highest",
        },
    )
    grounded = ground_title_mentions(message, patch, ChatState())
    assert grounded["excluded_title_terms"] == ["Spiderman"]
    assert grounded["semantic_query"] is None
    assert grounded["disliked_titles"] == []
    assert grounded["ordering"] == "imdb_highest"
    assert title_has_term("Spider-Man: No Way Home (2021)", "Spiderman")
    assert title_has_term("Untitled Spider-Man Reboot (2017)", "Spiderman")
    assert not title_has_term("Avengers: Infinity War (2018)", "Spiderman")
    assert explicit_title_exclusions("excluding comedy movies") == []


def test_language_model_cannot_invent_a_title_exclusion():
    with pytest.raises(ValueError, match="film not named"):
        ground_title_mentions(
            "Show me Tom Holland movies",
            {"excluded_title_terms": ["Spider-Man"]},
            ChatState(),
        )
