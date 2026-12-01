"""Shared candidate and feature construction for the local learned ranker."""

from collections import defaultdict

import numpy as np

from src.recommenders.course_cascade import unit

FEATURES = (
    "cascade_score",
    "content_similarity",
    "positive_popularity",
    "positive_similarity",
    "negative_similarity",
    "genre_affinity",
    "release_age_years",
    "runtime_minutes",
    "year",
    "history_count_log",
    "history_positive_fraction",
    "history_negative_fraction",
    "selected100",
    "content100",
    "popularity100",
)
POOLS = {
    "selected100": 1,
    "selected_content": 3,
    "selected_popularity": 5,
    "all_sources": 7,
}


def top_k(ids, scores, k):
    """Resolve cutoff ties by movie ID, matching the cascade serving order."""
    if len(ids) <= k:
        return ids[np.lexsort((ids, -scores))].tolist()
    indices = np.argpartition(-scores, k - 1)[:k]
    threshold = scores[indices].min()
    tied = np.flatnonzero(scores >= threshold)
    return ids[tied[np.lexsort((ids[tied], -scores[tied]))[:k]]].tolist()


def candidate_sets(ids, content, popularity):
    selected = 0.1 * content + 0.9 * popularity
    selected100 = top_k(ids, selected, 100)
    content100 = top_k(ids, content, 100)
    popularity100 = top_k(ids, popularity, 100)
    return {
        "selected10": selected100[:10],
        "selected100": selected100,
        "content100": content100,
        "popularity100": popularity100,
        "union50_50": sorted(set(content100[:50]) | set(popularity100[:50])),
        "union100_100": sorted(set(content100) | set(popularity100)),
    }


def source_flags(groups):
    flags = defaultdict(int)
    for name, bit in (("selected100", 1), ("content100", 2), ("popularity100", 4)):
        for movie in groups[name]:
            flags[movie] |= bit
    candidates = np.array(sorted(flags), dtype=np.int64)
    return candidates, np.array([flags[movie] for movie in candidates], dtype=np.int8)


def signed_profile(model, latest, *, positive):
    positions = [
        model.positions[movie]
        for movie, (rating, timestamp) in latest.items()
        if movie in model.positions
        and model.release[model.positions[movie]] <= timestamp
        and (rating >= 4 if positive else rating <= 2)
    ]
    if not positions:
        return None
    return unit(model.features[positions].mean(axis=0).A1)


def genre_affinities(model, latest):
    sums = defaultdict(float)
    counts = defaultdict(int)
    for movie, (rating, _) in latest.items():
        for genre in model.metadata.get(movie, {}).get("genres", []):
            sums[genre] += rating - 3.0
            counts[genre] += 1
    return {genre: sums[genre] / counts[genre] for genre in counts}


def feature_matrix(model, latest, timestamp, eligible, content, popularity, candidates, flags):
    positions = np.array([model.positions[int(movie)] for movie in candidates])
    local = np.searchsorted(eligible, positions)
    if np.any(local >= len(eligible)) or np.any(eligible[local] != positions):
        raise ValueError("Ranker candidate is outside the filtered catalog")
    positive_profile = signed_profile(model, latest, positive=True)
    negative_profile = signed_profile(model, latest, positive=False)
    positive_similarity = (
        np.asarray(model.features[positions] @ positive_profile).ravel()
        if positive_profile is not None
        else np.zeros(len(candidates))
    )
    negative_similarity = (
        np.asarray(model.features[positions] @ negative_profile).ravel()
        if negative_profile is not None
        else np.zeros(len(candidates))
    )
    ratings = [rating for rating, _ in latest.values()]
    history_count = len(ratings)
    positives = sum(rating >= 4 for rating in ratings)
    negatives = sum(rating <= 2 for rating in ratings)
    affinities = genre_affinities(model, latest)
    genre_scores = [
        float(np.mean([affinities.get(g, 0.0) for g in model.metadata[int(movie)]["genres"]]))
        if model.metadata[int(movie)]["genres"]
        else 0.0
        for movie in candidates
    ]
    return np.column_stack(
        (
            0.1 * content[local] + 0.9 * popularity[local],
            content[local],
            popularity[local],
            positive_similarity,
            negative_similarity,
            genre_scores,
            (timestamp - model.release[positions]) / 31557600.0,
            model.minutes[positions],
            model.years[positions],
            np.full(len(candidates), np.log1p(history_count)),
            np.full(len(candidates), positives / max(1, history_count)),
            np.full(len(candidates), negatives / max(1, history_count)),
            (flags & 1) > 0,
            (flags & 2) > 0,
            (flags & 4) > 0,
        )
    ).astype(np.float32)
