"""Course cascade: filter the catalog, then rank eligible movies by content and popularity."""

import re
import time
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from src.api.preview_schemas import MovieCard, PreviewRequest, RecommendationPanel


def normalize_text(text):
    """Use a single term for the common spellings of the catalog's Sci-Fi genre."""
    return re.sub(r"\b(?:sci[\s-]?fi|science[\s-]+fiction)\b", "scifi", text, flags=re.I)


def display_title(title, verified_year):
    """Avoid showing an old title suffix that conflicts with the catalog year."""
    suffix = re.search(r"\s*\((\d{4})\)$", title)
    if suffix and verified_year is not None and int(suffix.group(1)) != verified_year:
        return title[: suffix.start()].rstrip()
    return title


def title_key(title):
    """Match a named film, including MovieLens titles with a trailing article."""
    primary = re.sub(r"\s*\(\d{4}\)$", "", title).split(" (")[0]
    article = re.fullmatch(r"(.+), (The|A|An)", primary, flags=re.I)
    if article:
        primary = f"{article.group(2)} {article.group(1)}"
    return re.sub(r"[^a-z0-9]+", " ", primary.casefold()).strip()


def title_keys(title):
    """Index the displayed title and its parenthetical alternative titles."""
    base = re.sub(r"\s*\(\d{4}\)$", "", title)
    return {title_key(part) for part in [base, *re.findall(r"\(([^()]*)\)", base)]}


def actor_key(name):
    """Match credited cast names case insensitively without guessing an identity."""
    return " ".join(name.casefold().split())


def title_exclusion_key(text):
    """Compare franchise words while treating Spider-Man and Spiderman alike."""
    value = re.sub(r"[^a-z0-9]+", " ", text.casefold()).strip()
    return re.sub(r"\bspider man\b", "spiderman", value)


def title_has_term(title, term):
    title_key = f" {title_exclusion_key(title)} "
    term_key = f" {title_exclusion_key(term)} "
    return bool(term_key.strip()) and term_key in title_key


def unit(vector):
    norm = np.linalg.norm(vector)
    return vector / norm if norm > 1e-8 else None


class CourseCascade:
    def __init__(
        self,
        catalog_path,
        split_path,
        con,
        *,
        content_weight_no_text=1.0,
        content_weight_with_text=1.0,
    ):
        self.con, self.split = con, Path(split_path)
        self.content_weight_no_text = content_weight_no_text
        self.content_weight_with_text = content_weight_with_text
        self.ranker = None
        self.ranker_pool = None
        rows = con.execute(
            "SELECT c.movieId, title, c.year, runtimeMinutes, runtimeImputed, imdbRating, genres, "
            'directors, "cast", titleType, availableFromTimestamp FROM read_parquet(?) c '
            "LEFT JOIN read_parquet(?) a USING (movieId) ORDER BY c.movieId",
            [str(catalog_path), str(self.split / "movie_availability.parquet")],
        ).fetchall()
        self.metadata = {}
        docs = []
        self.genres = {}
        self.titles = {}
        self.actor_positions = {}
        self.actor_labels = {}
        for row_index, row in enumerate(rows):
            movie, title, year, minutes, imputed, imdb, genres, directors, cast, kind, _ = row
            self.metadata[movie] = {
                "movieId": movie,
                "title": title,
                "displayTitle": display_title(title, year),
                "year": year,
                "runtimeMinutes": minutes,
                "runtimeImputed": imputed,
                "imdbRating": imdb,
                "genres": genres or [],
                "titleType": kind,
            }
            for key in title_keys(title):
                self.titles.setdefault(key, []).append(movie)
            if kind == "movie":
                for name in dict.fromkeys(cast or []):
                    if not name:
                        continue
                    key = actor_key(name)
                    if key:
                        self.actor_positions.setdefault(key, []).append(row_index)
                        self.actor_labels.setdefault(key, name)
            for genre in genres or []:
                key = genre.casefold()
                if key not in self.genres:
                    self.genres[key] = np.zeros(len(rows), dtype=bool)
                self.genres[key][row_index] = True
            fields = [re.sub(r"\s*\(\d{4}\)\s*$", "", title), *(genres or [])]
            fields.extend(name for name in (directors or []) + (cast or []) if name)
            docs.append(normalize_text(" ".join(fields)))
        self.ids = np.asarray(list(self.metadata), dtype=np.int64)
        if not len(rows) or len(self.ids) != len(rows):
            raise ValueError("The cascade requires a nonempty catalog with unique movie IDs.")
        self.positions = {movie: pos for pos, movie in enumerate(self.metadata)}
        self.years = np.array([r[2] for r in rows], dtype=float)
        self.minutes = np.array([r[3] for r in rows], dtype=float)
        self.imputed = np.array([r[4] for r in rows], dtype=bool)
        self.imdb = np.array([r[5] for r in rows], dtype=float)
        # A missing release year always fails the availability gate, even on a current request.
        self.release = np.array([r[10] if r[10] is not None else np.inf for r in rows])
        self.vectorizer = TfidfVectorizer(
            strip_accents="unicode", stop_words="english", dtype=np.float32, norm="l2"
        )
        self.features = self.vectorizer.fit_transform(docs)

    def resolve_actor(self, name):
        """Return the credited name only when films in this catalog match it."""
        return self.actor_labels.get(actor_key(name))

    def resolve_seed_movie(self, title, timestamp=None, *, kind=None):
        """Resolve a named film, preferring a well-known series entry over an obscure namesake."""
        key = title_key(title)
        if not key:
            return None
        exact = self.titles.get(key, [])
        series = [
            movie
            for movie, row in self.metadata.items()
            if title_key(row["title"]).startswith(key + " ")
        ]
        year = re.search(r"\((\d{4})\)\s*$", title)
        timestamp = int(time.time()) if timestamp is None else timestamp
        candidates = list(dict.fromkeys([*exact, *series]))
        candidates = [m for m in candidates if self.release[self.positions[m]] <= timestamp]
        if kind == "film":
            candidates = [m for m in candidates if self.metadata[m]["titleType"] == "movie"]
        elif kind == "series":
            candidates = [
                m
                for m in candidates
                if self.metadata[m]["titleType"] in {"tvSeries", "tvMiniSeries"}
            ]
        elif kind not in {None, "unknown"}:
            raise ValueError("Unsupported title kind")
        if year:
            candidates = [m for m in candidates if self.metadata[m]["year"] == int(year.group(1))]
        if not candidates:
            return None
        counts, _ = self._popularity(
            np.array([self.positions[m] for m in candidates], dtype=np.int64), timestamp
        )
        popularity = dict(zip(candidates, counts, strict=True))

        def preference(movie):
            return (
                popularity[movie],
                self.metadata[movie]["imdbRating"] or -1,
                self.metadata[movie]["year"] or -1,
                -movie,
            )

        if year:
            return max(candidates, key=preference)
        exact = [m for m in exact if m in popularity]
        if exact:
            named = max(exact, key=preference)
            alternative = max(candidates, key=preference)
            if popularity[alternative] >= max(100, 10 * max(1, popularity[named])):
                return alternative
            return named
        popular = max(candidates, key=preference)
        return popular if popularity[popular] >= 100 else None

    def _past_ratings(self, request, history):
        if history is None:
            history = (
                self.con.execute(
                    "SELECT movieId,rating,timestamp FROM read_parquet(?) "
                    "WHERE userId=? AND timestamp<? ORDER BY timestamp,movieId",
                    [str(self.split / "train.parquet"), request.user_id, request.timestamp],
                ).fetchall()
                if request.user_id is not None
                else []
            )
        latest = {}
        supplied = [(r.movie_id, r.rating, r.timestamp) for r in request.ratings]
        if any(movie not in self.positions for movie, _, _ in supplied):
            raise ValueError("Supplied rating is outside the catalog")
        # Manual events at the same timestamp take precedence over saved events.
        for movie, rating, event_time in (*history, *supplied):
            if event_time < request.timestamp and (
                movie not in latest or event_time >= latest[movie][1]
            ):
                latest[movie] = (rating, event_time)
        return latest

    def _eligible(self, request, watched):
        limits = request.constraints
        mask = self.release <= request.timestamp
        if request.exclude_watched and watched:
            mask[[self.positions[m] for m in watched if m in self.positions]] = False
        for values, minimum, maximum in (
            (self.years, limits.year_min, limits.year_max),
            (self.minutes, limits.runtime_min, limits.runtime_max),
            (self.imdb, limits.imdb_min, limits.imdb_max),
        ):
            if minimum is not None:
                mask &= values >= minimum
            if maximum is not None:
                mask &= values <= maximum
        if limits.runtime_min is not None or limits.runtime_max is not None:
            if not request.include_estimated_runtime:
                mask &= ~self.imputed
        for genre in limits.genres_all:
            mask &= self.genres.get(genre.casefold(), False)
        for genre in request.excluded_genres:
            if genre.casefold() in self.genres:
                mask &= ~self.genres[genre.casefold()]
        if request.actor_name is not None:
            actor_mask = np.zeros(len(self.ids), dtype=bool)
            actor_mask[self.actor_positions.get(actor_key(request.actor_name), [])] = True
            mask &= actor_mask
        if request.company_movie_ids is not None:
            mask &= np.isin(self.ids, request.company_movie_ids)
        if request.excluded_title_terms:
            for position, movie_id in enumerate(self.ids):
                if mask[position] and any(
                    title_has_term(self.metadata[int(movie_id)]["displayTitle"], term)
                    for term in request.excluded_title_terms
                ):
                    mask[position] = False
        return np.flatnonzero(mask)

    def _profile(self, latest, request):
        rows, weights = [], []
        for movie, (rating, event_time) in latest.items():
            pos = self.positions.get(movie)
            if pos is not None and self.release[pos] <= event_time and rating != 3.0:
                rows.append(pos)
                weights.append(rating - 3.0)
        profile = None
        if rows:
            profile = unit(self.features[rows].T @ np.asarray(weights, dtype=np.float32))
        text = request.text or request.query
        if text:
            query = self.vectorizer.transform([normalize_text(text)])
            if query.nnz:
                keywords = query.toarray()[0]
                profile = keywords if profile is None else unit(profile + keywords)
        return profile

    def _popularity(self, eligible, timestamp):
        # Only training events before the request contribute to popularity.
        counts = dict(
            self.con.execute(
                "SELECT movieId, count(*) FROM read_parquet(?) "
                "WHERE rating>=4 AND timestamp<? GROUP BY movieId",
                [str(self.split / "train_feature_events.parquet"), timestamp],
            ).fetchall()
        )
        raw = np.array([counts.get(self.ids[pos], 0) for pos in eligible])
        scores = np.log1p(raw)
        if len(scores) and scores.max():
            scores /= scores.max()
        return raw, scores

    def recommend(self, request, *, history=None, watched=()):
        """Supply preloaded training history and extra watched IDs for offline evaluation."""
        request = PreviewRequest.model_validate(request)
        started = time.perf_counter()
        latest = self._past_ratings(request, history)
        eligible = self._eligible(request, set(latest).union(watched))
        notices, movies = [], []
        similarity = None
        if request.similar_to_movie_id is not None:
            seed = self.metadata.get(request.similar_to_movie_id)
            if seed is None:
                raise ValueError("The similar-film reference is outside the catalog")
            seed_genres = set(seed["genres"])
            if not seed_genres:
                eligible = np.empty(0, dtype=np.int64)
            else:
                overlap = np.array(
                    [
                        len(set(self.metadata[int(self.ids[pos])]["genres"]) & seed_genres)
                        for pos in eligible
                    ],
                    dtype=np.int16,
                )
                eligible = eligible[
                    (overlap >= min(2, len(seed_genres)))
                    & (self.ids[eligible] != request.similar_to_movie_id)
                ]
                similarity = seed_genres
        if len(eligible):
            ordering = request.ordering
            use_ranker = False
            if ordering in {
                "imdb_highest",
                "imdb_lowest",
                "newest",
                "oldest",
                "shortest",
                "longest",
            }:
                values = {
                    "imdb_highest": self.imdb,
                    "imdb_lowest": self.imdb,
                    "newest": self.years,
                    "oldest": self.years,
                    "shortest": self.minutes,
                    "longest": self.minutes,
                }[ordering]
                eligible = eligible[np.isfinite(values[eligible])]
                key = (
                    -values[eligible]
                    if ordering in {"imdb_highest", "newest", "longest"}
                    else values[eligible]
                )
                order = eligible[np.lexsort((self.ids[eligible], key))[: request.limit]]
            elif ordering in {"most_popular", "least_popular"}:
                counts, _ = self._popularity(eligible, request.timestamp)
                key = -counts if ordering == "most_popular" else counts
                order = eligible[np.lexsort((self.ids[eligible], key))[: request.limit]]
            else:
                profile = None if similarity is not None else self._profile(latest, request)
                use_ranker = (
                    similarity is None
                    and self.ranker is not None
                    and bool(latest)
                    and not (request.text or request.query)
                )
            if similarity is not None and ordering == "recommended":
                _, popularity = self._popularity(eligible, request.timestamp)
                genre_score = np.array(
                    [
                        len(set(self.metadata[int(self.ids[pos])]["genres"]) & similarity)
                        / (
                            len(similarity)
                            + 0.25
                            * len(set(self.metadata[int(self.ids[pos])]["genres"]) - similarity)
                        )
                        for pos in eligible
                    ]
                )
                rating_score = np.clip((np.nan_to_num(self.imdb[eligible], nan=0) - 5) / 4, 0, 1)
                scores = 0.6 * genre_score + 0.25 * rating_score + 0.15 * popularity
                order = eligible[np.lexsort((self.ids[eligible], -scores))[: request.limit]]
            elif ordering in {"recommended", "least_recommended"} and use_ranker:
                from src.recommenders.all_ratings_features import (
                    POOLS,
                    candidate_sets,
                    feature_matrix,
                    source_flags,
                )

                content = (
                    np.asarray(self.features[eligible] @ profile).ravel()
                    if profile is not None
                    else np.zeros(len(eligible))
                )
                maximum = np.max(np.abs(content)) if len(content) else 0
                if maximum:
                    content /= maximum
                _, popularity = self._popularity(eligible, request.timestamp)
                groups = candidate_sets(self.ids[eligible], content, popularity)
                candidates, flags = source_flags(groups)
                chosen = (flags & POOLS[self.ranker_pool]) > 0
                candidates, flags = candidates[chosen], flags[chosen]
                matrix = feature_matrix(
                    self,
                    latest,
                    request.timestamp,
                    eligible,
                    content,
                    popularity,
                    candidates,
                    flags,
                )
                scores = self.ranker.predict(matrix)
                key = -scores if ordering == "recommended" else scores
                order = [
                    self.positions[int(movie)]
                    for movie in candidates[np.lexsort((candidates, key))[: request.limit]]
                ]
            elif ordering in {"recommended", "least_recommended"} and profile is None:
                counts, popularity = self._popularity(eligible, request.timestamp)
                key = -popularity if ordering == "recommended" else popularity
                order = eligible[np.lexsort((self.ids[eligible], key))[: request.limit]]
                notices.append("Showing popular eligible films based on earlier aggregate ratings.")
            elif ordering in {"recommended", "least_recommended"}:
                # Stage two never scores a rejected movie.
                content = np.asarray(self.features[eligible] @ profile).ravel()
                maximum = np.max(np.abs(content)) if len(content) else 0
                if maximum:
                    content /= maximum
                weight = (
                    self.content_weight_with_text
                    if request.text or request.query
                    else self.content_weight_no_text
                )
                if weight < 1:
                    counts, popularity = self._popularity(eligible, request.timestamp)
                else:
                    popularity = np.zeros(len(eligible))
                scores = weight * content + (1 - weight) * popularity
                key = -scores if ordering == "recommended" else scores
                order = eligible[np.lexsort((self.ids[eligible], key))[: request.limit]]
            for index in order:
                row = self.metadata[self.ids[index]]
                if ordering in {"imdb_highest", "imdb_lowest"}:
                    detail = "Ordered by catalog IMDb rating."
                elif ordering in {"newest", "oldest"}:
                    detail = "Ordered by catalog release year."
                elif ordering in {"shortest", "longest"}:
                    detail = "Ordered by catalog runtime."
                elif ordering in {"most_popular", "least_popular"}:
                    detail = "Ordered by earlier positive-rating popularity."
                elif ordering == "least_recommended" and use_ranker:
                    detail = "Lowest predicted match within the generated candidate pool."
                elif similarity is not None and ordering == "recommended":
                    detail = (
                        "Matched by shared genres, catalog IMDb rating and aggregate popularity."
                    )
                elif ordering == "least_recommended" and profile is not None:
                    detail = "Lowest content match among eligible films."
                elif ordering == "least_recommended":
                    detail = "Lowest earlier positive-rating popularity."
                elif use_ranker:
                    detail = "Ranked using earlier high and low ratings, content and popularity."
                elif profile is not None:
                    detail = "Ranked by content similarity and earlier positive-rating popularity."
                else:
                    detail = (
                        "Ordered by the number of earlier training ratings of at least 4 stars."
                    )
                movies.append(
                    MovieCard(
                        movie_id=row["movieId"],
                        title=row["displayTitle"],
                        year=row["year"],
                        runtime_minutes=row["runtimeMinutes"],
                        runtime_imputed=row["runtimeImputed"],
                        imdb_rating=row["imdbRating"],
                        genres=row["genres"],
                        estimated_rating=None,
                        explanation=detail,
                    )
                )
            if not movies and not notices:
                notices.append("No eligible movies have the catalog value needed for that order.")
        else:
            notices.append("No eligible movies match your filters. Try relaxing a requirement.")
        return RecommendationPanel(
            profile="cascade",
            movies=movies,
            notices=notices,
            seconds=time.perf_counter() - started,
        )
