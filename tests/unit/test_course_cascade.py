import duckdb
import pytest

from src.data.engine import copy_parquet
from src.recommenders.course_cascade import CourseCascade, display_title


@pytest.fixture
def cascade(tmp_path):
    con = duckdb.connect()
    con.execute(
        "CREATE TABLE catalog(movieId INT,title VARCHAR,year INT,runtimeMinutes INT,"
        "runtimeImputed BOOLEAN,imdbRating DOUBLE,genres VARCHAR[],directors VARCHAR[], "
        '"cast" VARCHAR[],titleType VARCHAR)'
    )
    con.executemany(
        "INSERT INTO catalog VALUES (?,?,?,?,?,?,?,?,?,?)",
        [
            (
                1,
                "Night Colony",
                2000,
                90,
                False,
                8,
                ["Sci-Fi"],
                ["Lena Hill"],
                ["Eve Ames"],
                "movie",
            ),
            (
                2,
                "Colony Dawn",
                2001,
                90,
                False,
                8,
                ["Sci-Fi"],
                ["Lena Hill"],
                ["Eve Ames"],
                "movie",
            ),
            (3, "Autumn Masquerade", 2001, 92, True, 7, ["Comedy"], [], ["Mona Reed"], "movie"),
            (
                4,
                "Autumn Rose",
                2001,
                110,
                False,
                8,
                ["Comedy", "Romance"],
                [],
                ["Mona Reed"],
                "movie",
            ),
            (5, "Far Colony", 2030, 90, False, 9, ["Sci-Fi"], ["Lena Hill"], ["Eve Ames"], "movie"),
            (
                6,
                "Unknown Colony",
                None,
                90,
                False,
                9,
                ["Sci-Fi"],
                ["Lena Hill"],
                ["Eve Ames"],
                "movie",
            ),
            (7, "Glass", 2002, 88, False, None, ["Drama"], [], [], "movie"),
        ],
    )
    catalog = tmp_path / "catalog.parquet"
    copy_parquet(con, "FROM catalog ORDER BY movieId", catalog)
    copy_parquet(
        con,
        "SELECT movieId, CASE WHEN year IS NULL THEN NULL WHEN year=2030 THEN 1000 ELSE 50 END "
        "availableFromTimestamp FROM catalog",
        tmp_path / "movie_availability.parquet",
    )
    con.execute(
        "CREATE TABLE events AS SELECT * FROM (VALUES "
        "(1,1,5,80), (1,3,1,85), (2,7,4,100), (3,7,5,199), (4,2,5,200), (5,2,5,201), "
        "(1,2,5,240), (6,1,4,30)) t(userId,movieId,rating,timestamp)"
    )
    copy_parquet(con, "FROM events", tmp_path / "train.parquet")
    copy_parquet(con, "FROM events WHERE timestamp>=50", tmp_path / "train_feature_events.parquet")
    try:
        yield CourseCascade(catalog, tmp_path, con)
    finally:
        con.close()


def ids(panel):
    return [m.movie_id for m in panel.movies]


def run(cascade, **args):
    return cascade.recommend({"timestamp": 200, **args})


def test_ranking_obeys_all_filters_even_for_exact_title_and_crew_matches(cascade):
    result = run(
        cascade,
        text="Colony Dawn Lena Hill",
        constraints={"year_min": 2001, "year_max": 2001, "runtime_max": 100, "imdb_min": 7.5},
        excluded_genres=["Romance"],
    )
    assert ids(result) == [2]
    empty = run(
        cascade,
        text="Colony Dawn Lena Hill",
        constraints={"genres_all": ["Sci-Fi", "Drama"]},
    )
    assert not empty.movies and empty.notices


def test_actor_search_uses_credited_cast_and_keeps_other_filters(cascade):
    assert cascade.resolve_actor("  EVE   AMES ") == "Eve Ames"
    matched = run(
        cascade,
        actor_name="eve ames",
        constraints={"year_min": 2001, "year_max": 2001, "genres_all": ["Sci-Fi"]},
        exclude_watched=False,
    )
    assert ids(matched) == [2]
    assert not run(cascade, actor_name="Lena Hill", exclude_watched=False).movies
    assert not run(cascade, actor_name="Unknown Actor", exclude_watched=False).movies


def test_company_candidate_gate_preserves_exact_filters(cascade):
    result = run(
        cascade,
        company_movie_ids=[1, 3],
        constraints={"genres_all": ["Sci-Fi"]},
        exclude_watched=False,
    )
    assert ids(result) == [1]
    assert not run(cascade, company_movie_ids=[], exclude_watched=False).movies


def test_imdb_range_is_inclusive_and_reversed_range_is_rejected(cascade):
    result = run(cascade, constraints={"imdb_min": 7, "imdb_max": 8}, exclude_watched=False)
    assert {m.imdb_rating for m in result.movies} == {7, 8}
    assert all(7 <= m.imdb_rating <= 8 for m in result.movies)
    with pytest.raises(ValueError):
        run(cascade, constraints={"imdb_min": 8, "imdb_max": 7})


def test_catalog_orders_use_the_requested_direction_after_filters(cascade):
    common = {"exclude_watched": False, "constraints": {"imdb_min": 7}, "limit": 3}
    high = run(cascade, ordering="imdb_highest", **common)
    low = run(cascade, ordering="imdb_lowest", **common)
    assert [m.imdb_rating for m in high.movies] == [8, 8, 8]
    assert [m.imdb_rating for m in low.movies] == [7, 8, 8]
    newest = run(cascade, ordering="newest", **common)
    assert [m.year for m in newest.movies] == [2001, 2001, 2001]
    oldest = run(cascade, ordering="oldest", **common)
    assert [m.year for m in oldest.movies] == [2000, 2001, 2001]
    shortest = run(cascade, ordering="shortest", **common)
    assert [m.runtime_minutes for m in shortest.movies] == [90, 90, 92]
    longest = run(cascade, ordering="longest", **common)
    assert [m.runtime_minutes for m in longest.movies] == [110, 92, 90]


def test_display_title_uses_verified_year_when_title_suffix_disagrees():
    assert display_title("What About Love (2020)", 2024) == "What About Love"
    assert display_title("Wicked (2024)", 2024) == "Wicked (2024)"


def test_similar_film_requires_an_exact_catalog_title_and_shared_genres(cascade):
    assert cascade.resolve_seed_movie("Night Colony") == 1
    assert cascade.resolve_seed_movie("Colony") is None
    result = run(cascade, similar_to_movie_id=4, exclude_watched=False)
    assert not result.movies  # No other eligible film has both Comedy and Romance.
    with pytest.raises(ValueError, match="outside the catalog"):
        run(cascade, similar_to_movie_id=999)


def test_inferred_runtime_is_visible_and_consent_changes_hard_limits(cascade):
    args = {"constraints": {"genres_all": ["Comedy"], "runtime_min": 91, "runtime_max": 92}}
    assert not run(cascade, **args).movies
    allowed = run(cascade, include_estimated_runtime=True, **args)
    assert [(r.movie_id, r.runtime_minutes, r.runtime_imputed) for r in allowed.movies] == [
        (3, 92, True)
    ]
    args["constraints"]["runtime_max"] = 91
    assert not run(cascade, include_estimated_runtime=True, **args).movies
    unrestricted = run(cascade, text="masquerade")
    assert unrestricted.movies[0].movie_id == 3 and unrestricted.movies[0].runtime_imputed


def test_signed_ratings_and_text_order_only_survivors_and_exclude_watched(cascade):
    positive = {"movie_id": 1, "rating": 5.0, "timestamp": 80}
    negative = {"movie_id": 1, "rating": 0.5, "timestamp": 80}
    favorite = ids(run(cascade, ratings=[positive]))
    disliked = ids(run(cascade, ratings=[negative]))
    assert set(favorite) == set(disliked) == {2, 3, 4, 7}
    assert favorite[0] == 2 and disliked[-1] == 2
    assert ids(run(cascade, text="science fiction", user_id=1))[0] == 2
    text = run(cascade, text="autumn masquerade", excluded_genres=["Romance"])
    assert ids(text)[0] == 3
    assert all(m.estimated_rating is None for m in text.movies)


def test_saved_supplied_and_bulk_history_have_same_point_in_time_behavior(cascade):
    saved = ids(run(cascade, user_id=1))
    supplied = [(1, 5, 80), (3, 1, 85), (2, 5, 240)]
    assert saved == ids(cascade.recommend({"timestamp": 200}, history=supplied))
    assert saved[0] == 2 and 1 not in saved and 3 not in saved
    assert 2 not in ids(cascade.recommend({"timestamp": 200}, history=supplied, watched=[2]))
    # An equal-time manual revision overrides the saved signal.
    revised = run(cascade, user_id=1, ratings=[{"movie_id": 1, "rating": 1, "timestamp": 80}])
    assert ids(revised)[-1] == 2
    unknown = [{"movie_id": 400, "rating": 5, "timestamp": 100}]
    with pytest.raises(ValueError, match="outside the catalog"):
        run(cascade, ratings=unknown)


def test_release_and_strict_train_cutoff_also_govern_no_signal_fallback(cascade):
    result = run(cascade)
    assert ids(result)[0] == 7
    assert 5 not in ids(result) and 6 not in ids(result)
    assert result.notices
    # Rating 1 was recorded before movie 1 existed: watched, ineligible as profile evidence.
    before_release = run(cascade, user_id=6)
    assert before_release.notices and ids(before_release)[0] == 7 and 1 not in ids(before_release)
    assert ids(run(cascade, user_id=6, exclude_watched=False)) == ids(result)
    assert ids(run(cascade, text="zzzzunknownword")) == ids(result)
    neutral = run(cascade, ratings=[{"movie_id": 1, "rating": 3, "timestamp": 80}])
    assert neutral.notices and 1 not in ids(neutral)


def test_selected_blend_promotes_earlier_positive_training_evidence(cascade):
    content_only = ids(run(cascade, user_id=1))
    cascade.content_weight_no_text = 0.1
    blended = ids(run(cascade, user_id=1))
    assert content_only[0] == 2
    assert blended[0] == 7
    assert set(blended) == set(content_only)
    # Explicit text keeps the original content-first behavior.
    assert ids(run(cascade, user_id=1, text="science fiction"))[0] == 2
