"""Validate conversation changes before passing them to the existing cascade."""

import re
import time

from src.actors import client as actors
from src.api.preview_schemas import GENRES, ChatResponse, ChatState, PreviewRequest
from src.companies import client as companies

PATCH_KEYS = {
    "constraints",
    "intent",
    "movie_number",
    "reset",
    "genres_all",
    "excluded_genres",
    "excluded_title_terms",
    "year_min",
    "year_max",
    "runtime_max",
    "imdb_min",
    "imdb_max",
    "semantic_query",
    "actor_name",
    "company_name",
    "liked_titles",
    "disliked_titles",
    "include_estimated_runtime",
    "limit",
    "ordering",
}
CONSTRAINT_KEYS = {"genres_all", "year_min", "year_max", "runtime_max", "imdb_min", "imdb_max"}
YEAR_MENTION = re.compile(r"\b\d{4}\b|\b\d{2}s\b")
YEAR = r"\d{4}"
YEAR_RANGE = re.compile(
    rf"\b(?:from|between)\s+(?P<start>{YEAR})\s+(?:to|and|through|[-–])\s+"
    rf"(?P<end>{YEAR})\b|\b(?P<dash_start>{YEAR})\s*[-–]\s*(?P<dash_end>{YEAR})\b",
    re.I,
)
YEAR_DECADE = re.compile(r"\b(?P<start>\d{3}0)s\b", re.I)
YEAR_AFTER = re.compile(rf"\b(?:after|later than)\s+(?P<year>{YEAR})\b", re.I)
YEAR_BEFORE = re.compile(rf"\b(?:before|earlier than)\s+(?P<year>{YEAR})\b", re.I)
YEAR_SINCE = re.compile(rf"\b(?:since|from)\s+(?P<year>{YEAR})\b", re.I)
YEAR_THROUGH = re.compile(rf"\b(?:through|until|up to)\s+(?P<year>{YEAR})\b", re.I)
YEAR_EXACT = re.compile(
    rf"\b(?:in|on|during|of|released in|only)\s+(?P<year>{YEAR})\b|"
    rf"\b(?P<film_year>{YEAR})\s+(?:\w+\s+){{0,2}}(?:movies?|films?)\b",
    re.I,
)
TIME_VALUE = re.compile(
    r"\b(?:\d+|one|two|three|four|five|six)\s*(?:hours?|minutes?|mins?|h)\b", re.I
)
TIME_CLEAR = re.compile(
    r"\b(?:no time limit|any length|any runtime|remove (?:the )?time limit)\b", re.I
)
RATING_VALUE = re.compile(r"\b(?:imdb|rating|rated|score)\b.*\b\d+(?:\.\d+)?\b", re.I)
RATING_CEILING = re.compile(
    r"\b(?:nothing|no(?:thing)?)\s+(?:rated\s+)?(?:above|over|higher than)\s+"
    r"(?:an?\s+)?(?:imdb\s+)?(?:rating\s+(?:of\s+)?)?(?P<rating>\d+(?:\.\d+)?)\b",
    re.I,
)
RATING_CLEAR = re.compile(r"\b(?:any rating|no rating limit|remove (?:the )?rating limit)\b", re.I)
YEAR_CLEAR = re.compile(r"\b(?:any year|no year limit|remove (?:the )?year limit)\b", re.I)
ESTIMATE_ALLOW = re.compile(
    r"\b(?:allow|include|including|accept|use)\s+(?:\w+\s+){0,3}"
    r"(?:estimates?|estimated|average|imputed)\b|"
    r"\b(?:estimated|approximate|average|imputed)\s+(?:\w+\s+){0,3}"
    r"(?:okay|ok|fine|allowed|acceptable)\b",
    re.I,
)
ESTIMATE_DENY = re.compile(
    r"\b(?:do not|don't|without|exclude|avoid|no)\s+(?:\w+\s+){0,2}"
    r"(?:estimates?|estimated|average|imputed)\b",
    re.I,
)
NUMBER_WORDS = {
    word: number
    for number, word in enumerate(
        (
            "one",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "eleven",
            "twelve",
            "thirteen",
            "fourteen",
            "fifteen",
            "sixteen",
            "seventeen",
            "eighteen",
            "nineteen",
            "twenty",
        ),
        1,
    )
}
COUNT_TOKEN = r"(?:\d{1,3}|" + "|".join(NUMBER_WORDS) + r")"
COUNT_WITH_NOUN = re.compile(
    rf"\b(?P<count>{COUNT_TOKEN})\b(?!\s*(?:stars?|/10)\b)"
    r"(?:\s+\w+){0,3}\s+(?:movies?|films?|recommendations?|suggestions?)\b",
    re.I,
)
COUNT_FOLLOWUP = re.compile(
    rf"\b(?:make it|only|just|top|least|bottom|best|worst|first|last|"
    rf"highest|lowest|give me|show me|i want)\s+"
    rf"(?P<count>{COUNT_TOKEN})\b(?!\s*(?:stars?|/10)\b)",
    re.I,
)
SINGULAR_FILM = re.compile(
    r"\b(?:a|an)\s+(?:\w+\s+){0,2}(?:film|movie|recommendation|suggestion)\b", re.I
)
ORDER_CUE = re.compile(
    r"\b(?:top|best|least|bottom|worst|highest|lowest|newest|oldest|"
    r"shortest|longest|most|popular|sort|order|rank|recent|earliest)\b",
    re.I,
)
TOP_WITHOUT_OTHER_AXIS = re.compile(r"\b(?:top|best)\b", re.I)
OTHER_ORDER_AXIS = re.compile(
    r"\b(?:newest|oldest|recent|earliest|shortest|longest|most popular|least popular)\b",
    re.I,
)
STANDALONE_REQUEST = re.compile(
    r"^\s*(?:please\s+)?(?:give me|show me|find|recommend|suggest|i want|"
    r"(?:movies?|films?)\s+(?:starring|featuring|with)|"
    r"(?:if\s+)?i\s+(?:liked|loved|enjoyed|disliked|hated))\b",
    re.I,
)
FOLLOWUP_CUE = re.compile(
    r"\b(?:now|same|more like|similar|without|also|keep|change|instead)\b", re.I
)
SIMILARITY_CUE = re.compile(
    r"\b(?:movies?|films?|something|more)\s+like\b|\bsimilar to\b|^\s*like\b", re.I
)
ACTOR_CUE = re.compile(r"\b(?:starring|featuring|actor|actress|cast)\b", re.I)
GENRE_WORDS = {
    genre: re.compile(
        rf"(?<!\w)(?:{re.escape(genre)}|{re.escape(genre)}s"
        + ("|comedies" if genre == "comedy" else "")
        + r")(?!\w)",
        re.I,
    )
    for genre in GENRES
}
GENRE_EXCLUSION_CUE = re.compile(
    r"\b(?:no|without|avoid|exclude|hate|hated|dislike|disliked|not|don't want)\b",
    re.I,
)
TITLE_EXCLUSION = re.compile(
    r"\b(?:excluding|exclude|without|avoid)\s+(?:the\s+)?"
    r"(?P<title>[a-z0-9][a-z0-9'’:\s-]{0,90}?)\s+"
    r"(?:movies?|films?|franchise|series)\b",
    re.I,
)


def starts_new_request(message):
    return bool(STANDALONE_REQUEST.search(message) and not FOLLOWUP_CUE.search(message))


def requested_count(message):
    """Read an explicit result count; rating and year numbers are not counts."""
    match = COUNT_WITH_NOUN.search(message) or COUNT_FOLLOWUP.search(message)
    if not match:
        return 1 if SINGULAR_FILM.search(message) else None
    token = match.group("count").casefold()
    return int(token) if token.isdecimal() else NUMBER_WORDS[token]


def stated_years(message):
    """Turn explicit release-year wording into exact bounds, independently of Qwen."""
    if YEAR_CLEAR.search(message):
        return {"year_min": None, "year_max": None}
    match = YEAR_RANGE.search(message)
    if match:
        start = match.group("start") or match.group("dash_start")
        end = match.group("end") or match.group("dash_end")
        return {"year_min": int(start), "year_max": int(end)}
    match = YEAR_DECADE.search(message)
    if match:
        start = int(match.group("start"))
        return {"year_min": start, "year_max": start + 9}
    for pattern, lower, offset in (
        (YEAR_AFTER, True, 1),
        (YEAR_BEFORE, False, -1),
        (YEAR_SINCE, True, 0),
        (YEAR_THROUGH, False, 0),
    ):
        match = pattern.search(message)
        if match:
            year = int(match.group("year")) + offset
            return {"year_min": year if lower else None, "year_max": None if lower else year}
    match = YEAR_EXACT.search(message)
    if match:
        year = int(match.group("year") or match.group("film_year"))
        return {"year_min": year, "year_max": year}
    return None


def ground_hard_limits(message, patch):
    """Do not let the parser add or clear an exact limit without user evidence."""
    patch = normalize_patch(patch)
    for key, pattern in (
        ("actor_name", r"\b(?:starring|featuring)\s+([^.!?;,\n]+)"),
        ("company_name", r"\b(?:produced|made)\s+by\s+([^.!?;,\n]+)"),
    ):
        match = re.search(pattern, message, re.I)
        if match and not patch.get(key):
            name = (
                re.split(
                    r"\s+\b(?:in|from|after|before|under|over|with|without|excluding|"
                    r"released|rated|rating|and|but|starring|featuring|produced|made)\b",
                    match.group(1),
                    maxsplit=1,
                    flags=re.I,
                )[0]
                .strip()
                .strip('"')
            )
            if name and len(name) <= 120:
                patch[key] = name
    evidence = {
        "year_min": YEAR_MENTION.search(message) or YEAR_CLEAR.search(message),
        "year_max": YEAR_MENTION.search(message) or YEAR_CLEAR.search(message),
        "runtime_max": TIME_VALUE.search(message) or TIME_CLEAR.search(message),
        "imdb_min": RATING_VALUE.search(message) or RATING_CLEAR.search(message),
        "imdb_max": RATING_VALUE.search(message) or RATING_CLEAR.search(message),
    }
    for key, supported in evidence.items():
        if not supported:
            patch.pop(key, None)
    year_bounds = stated_years(message)
    if year_bounds is not None:
        patch.update(year_bounds)
    ceiling = RATING_CEILING.search(message)
    if ceiling:
        patch.pop("imdb_min", None)
        patch["imdb_max"] = float(ceiling.group("rating"))
    if patch.get("include_estimated_runtime") is True and (
        not ESTIMATE_ALLOW.search(message) or ESTIMATE_DENY.search(message)
    ):
        patch.pop("include_estimated_runtime")
    count = requested_count(message)
    if count is None:
        patch.pop("limit", None)
    else:
        patch["limit"] = count
    if not ORDER_CUE.search(message):
        patch.pop("ordering", None)
    if starts_new_request(message):
        patch["reset"] = True
    if (
        patch.get("reset") is True
        and TOP_WITHOUT_OTHER_AXIS.search(message)
        and not OTHER_ORDER_AXIS.search(message)
        and not (patch.get("liked_titles") or patch.get("disliked_titles"))
    ):
        patch["ordering"] = "imdb_highest"
    return patch


def normalize_patch(patch):
    if not isinstance(patch, dict):
        raise ValueError("The language model returned an invalid preference patch")
    patch = dict(patch)
    nested = patch.pop("constraints", {})
    if not isinstance(nested, dict) or set(nested) - (PATCH_KEYS - {"constraints"}):
        raise ValueError("The language model returned an unsupported constraint")
    if set(nested) & set(patch):
        raise ValueError("The language model returned duplicate constraints")
    patch.update(nested)
    if set(patch) - PATCH_KEYS:
        raise ValueError("The language model returned an unsupported preference")
    return patch


def title_in_message(title, message):
    """Ground a parsed title in the viewer's own words, ignoring punctuation."""
    year = re.search(r"\((\d{4})\)\s*$", title)
    if year and year.group(1) not in message:
        return False
    title = re.sub(r"\s*\(\d{4}\)$", "", title)
    words = re.findall(r"[a-z0-9]+", message.casefold())
    named = re.findall(r"[a-z0-9]+", title.casefold())
    targets = {"".join(named)}
    if named and named[0] == "the":
        targets.add("".join(named[1:]))
    targets.discard("")
    longest = max((len(target) for target in targets), default=0)
    for start in range(len(words)):
        phrase = ""
        for word in words[start:]:
            phrase += word
            if phrase in targets:
                return True
            if len(phrase) > longest:
                break
    return False


def explicit_title_exclusions(message):
    """Read a named film or franchise after an explicit exclusion cue."""
    excluded = []
    for match in TITLE_EXCLUSION.finditer(message):
        title = match.group("title").strip()
        words = re.findall(r"[a-z0-9]+", title.casefold())
        if words and not all(word in GENRES or word in {"and", "or"} for word in words):
            excluded.append(title)
    return list(dict.fromkeys(excluded))


def ground_explicit_sentiments(message, patch):
    """Resolve duplicate polarity only when explicit viewer clauses are unambiguous."""
    named = []
    for key in ("liked_titles", "disliked_titles"):
        values = patch.get(key, [])
        named.append(
            {
                item["title"].casefold()
                for item in values
                if isinstance(item, dict) and isinstance(item.get("title"), str)
            }
            if isinstance(values, list)
            else set()
        )
    duplicated = named[0] & named[1]
    if not duplicated:
        return
    cues = list(
        re.finditer(
            r"\b(?P<cue>(?:(?:did|do)\s+not|didn't|don't)\s+(?:like|love|enjoy)|"
            r"disliked?|hated?|liked?|loved?|enjoy(?:ed|s)?)\b",
            message,
            re.I,
        )
    )
    if not cues:
        return
    for original in ("liked_titles", "disliked_titles"):
        if not isinstance(patch.get(original), list):
            continue
        for item in list(patch[original]):
            if not isinstance(item, dict) or not isinstance(item.get("title"), str):
                continue
            if item["title"].casefold() not in duplicated:
                continue
            signs = set()
            for index, cue in enumerate(cues):
                end = cues[index + 1].start() if index + 1 < len(cues) else len(message)
                clause = re.split(r"[.!?;]", message[cue.end() : end], maxsplit=1)[0]
                if title_in_message(item["title"], clause):
                    negative = cue.group().casefold().startswith(("dislike", "hate", "did", "do"))
                    prefix = re.split(r"[.!?;]", message[: cue.start()])[-1]
                    if not negative and re.search(
                        r"\b(?:not|never|hardly|rarely|cannot|can't|wouldn't|wasn't|didnt|dont)\b",
                        prefix,
                        re.I,
                    ):
                        continue
                    signs.add("disliked_titles" if negative else "liked_titles")
            if len(signs) == 1:
                target = signs.pop()
                if target != original:
                    if not isinstance(patch.get(target, []), list):
                        continue
                    patch[original].remove(item)
                    if not any(
                        other.get("title", "").casefold() == item["title"].casefold()
                        for other in patch.setdefault(target, [])
                        if isinstance(other, dict)
                    ):
                        patch[target].append(item)


def ground_title_mentions(message, patch, previous_state):
    """Reject fabricated titles and title-derived genre bans from Qwen."""
    ground_explicit_sentiments(message, patch)
    explicit_genres = {genre for genre, pattern in GENRE_WORDS.items() if pattern.search(message)}
    if patch.get("semantic_query") and SIMILARITY_CUE.search(message):
        for key in ("genres_all", "excluded_genres"):
            if key in patch and isinstance(patch[key], list):
                patch[key] = [genre for genre in patch[key] if genre.casefold() in explicit_genres]
    if not GENRE_EXCLUSION_CUE.search(message) and patch.get("excluded_genres"):
        requested = [
            genre for genre in patch["excluded_genres"] if genre.casefold() in explicit_genres
        ]
        patch["excluded_genres"] = []
        if requested:
            patch["genres_all"] = list(dict.fromkeys([*patch.get("genres_all", []), *requested]))
    explicit_exclusions = explicit_title_exclusions(message)
    if explicit_exclusions:
        retained = [] if patch.get("reset") else previous_state.excluded_title_terms
        patch["excluded_title_terms"] = list(dict.fromkeys([*retained, *explicit_exclusions]))
        if patch.get("semantic_query") and any(
            title_in_message(patch["semantic_query"], term) for term in explicit_exclusions
        ):
            patch["semantic_query"] = None
        if patch.get("disliked_titles"):
            patch["disliked_titles"] = [
                item
                for item in patch["disliked_titles"]
                if not any(
                    title_in_message(item.get("title", ""), term) for term in explicit_exclusions
                )
            ]
    if "excluded_title_terms" in patch:
        if not isinstance(patch["excluded_title_terms"], list):
            raise ValueError("The language model returned invalid film exclusions")
        for term in patch["excluded_title_terms"]:
            if not isinstance(term, str) or not term.strip():
                raise ValueError("The language model returned invalid film exclusions")
            if not title_in_message(term, message) and not any(
                term.casefold() == previous.casefold()
                for previous in previous_state.excluded_title_terms
            ):
                raise ValueError("The language model excluded a film not named by the viewer")
    previous = {
        item.title.casefold()
        for item in [*previous_state.liked_titles, *previous_state.disliked_titles]
    }
    actor = patch.get("actor_name")
    if actor is not None:
        if not isinstance(actor, str) or not actor.strip():
            raise ValueError("The language model returned an invalid actor name")
        if not title_in_message(actor, message) and (
            previous_state.actor_name is None
            or actor.casefold() != previous_state.actor_name.casefold()
        ):
            raise ValueError("The language model returned an actor not named by the viewer")
        if patch.get("semantic_query") == actor:
            patch["semantic_query"] = None
    company = patch.get("company_name")
    if company is not None:
        if not isinstance(company, str) or not company.strip():
            raise ValueError("The language model returned an invalid company name")
        if not title_in_message(company, message) and (
            previous_state.company_name is None
            or company.casefold() != previous_state.company_name.casefold()
        ):
            raise ValueError("The language model returned a company not named by the viewer")
        if patch.get("semantic_query") == company:
            patch["semantic_query"] = None
    for key in ("liked_titles", "disliked_titles"):
        if key not in patch:
            continue
        if not isinstance(patch[key], list):
            raise ValueError("The language model returned invalid title preferences")
        for item in patch[key]:
            if not isinstance(item, dict) or not isinstance(item.get("title"), str):
                raise ValueError("The language model returned invalid title preferences")
            if (
                not title_in_message(item["title"], message)
                and item["title"].casefold() not in previous
            ):
                raise ValueError("The language model returned a title not named by the viewer")
    if "liked_titles" in patch or "disliked_titles" in patch:
        patch["semantic_query"] = None
        if not any(genre in message.casefold() for genre in GENRES):
            patch.pop("excluded_genres", None)
            patch.pop("genres_all", None)
    return patch


def apply_patch(state, patch):
    patch = normalize_patch(patch)
    if patch.get("intent", "recommend") not in ("recommend", "explain"):
        raise ValueError("The language model returned an unsupported action")
    result = ChatState() if patch.get("reset") is True else state.model_copy(deep=True)
    data = result.model_dump()
    for key in CONSTRAINT_KEYS & patch.keys():
        data["constraints"][key] = patch[key]
    for key in (
        "excluded_genres",
        "excluded_title_terms",
        "semantic_query",
        "actor_name",
        "company_name",
        "liked_titles",
        "disliked_titles",
        "include_estimated_runtime",
        "limit",
        "ordering",
    ):
        if key in patch:
            data[key] = patch[key]
    return ChatState.model_validate(data)


def describe_movie(movie):
    facts = []
    if movie["genres"]:
        facts.append("It is listed as " + ", ".join(movie["genres"]) + ".")
    if movie["runtimeMinutes"] is not None:
        estimate = " (catalog estimate)" if movie["runtimeImputed"] else ""
        facts.append(f"It runs {movie['runtimeMinutes']} minutes{estimate}.")
    if movie["imdbRating"] is not None:
        facts.append(f"Its catalog IMDb rating is {movie['imdbRating']:g}/10.")
    return movie["displayTitle"] + ". " + " ".join(facts)


def chat(runtime, language_model, payload):
    started = time.perf_counter()
    previous = [runtime.cascade.metadata.get(movie_id) for movie_id in payload.previous_movie_ids]
    titles = [movie["displayTitle"] if movie is not None else "Unavailable" for movie in previous]
    new_request = starts_new_request(payload.message)
    parser_state = ChatState() if new_request else payload.state
    parser_titles = [] if new_request else titles
    patch = ground_hard_limits(
        payload.message, language_model.parse(payload.message, parser_state, parser_titles)
    )
    patch = ground_title_mentions(payload.message, patch, parser_state)
    state = apply_patch(parser_state, patch)
    if new_request or "semantic_query" in patch:
        state.similar_to_movie_id = None
    now = int(time.time())
    if (
        state.actor_name is None
        and state.semantic_query
        and state.similar_to_movie_id is None
        and "semantic_query" in patch
        and not SIMILARITY_CUE.search(payload.message)
    ):
        named_actor = runtime.cascade.resolve_actor(state.semantic_query)
        if named_actor or ACTOR_CUE.search(payload.message):
            state.actor_name = state.semantic_query
            state.semantic_query = None
    actor = None
    if state.actor_name and patch.get("intent") != "explain":
        named_actor = runtime.cascade.resolve_actor(state.actor_name)
        if named_actor is None:
            return ChatResponse(
                answer=f"I couldn't find films credited to {state.actor_name} in our data.",
                movies=[],
                state=state,
                notices=[],
                seconds=time.perf_counter() - started,
                mode="unavailable_actor",
            )
        state.actor_name = named_actor
        actor = actors.lookup_actor(named_actor)
        if actor["status"] != "ready":
            detail = (
                "Several people have this name. Please name a film that identifies the actor."
                if actor["status"] == "ambiguous"
                else "I couldn't verify that actor's identity in our data."
            )
            return ChatResponse(
                answer=detail,
                movies=[],
                state=state,
                notices=[],
                seconds=time.perf_counter() - started,
                mode="unavailable_actor",
            )
    if state.semantic_query and SIMILARITY_CUE.search(payload.message):
        state.similar_to_movie_id = runtime.cascade.resolve_seed_movie(state.semantic_query, now)
    if state.ordering == "least_recommended":
        state.ordering = "imdb_lowest"
    if patch.get("intent") == "explain":
        number = patch.get("movie_number")
        if type(number) is not int or number < 1 or number > len(previous):
            return ChatResponse(
                answer="Tell me which numbered film from my last list you mean.",
                movies=[],
                state=state,
                notices=[],
                seconds=time.perf_counter() - started,
                mode="movie_details",
            )
        movie = previous[number - 1]
        if movie is None:
            raise ValueError("Unknown movie in previous list")
        return ChatResponse(
            answer=describe_movie(movie),
            movies=[],
            state=state,
            notices=[],
            seconds=time.perf_counter() - started,
            mode="movie_details",
        )
    company = None
    if state.company_name:
        company = companies.lookup_company(state.company_name)
        if company["status"] == "ambiguous":
            suggestions = ", ".join(company.get("suggestions", [])[:4])
            return ChatResponse(
                answer=f"Which production company do you mean? Try its full name: {suggestions}.",
                movies=[],
                state=state,
                notices=[],
                seconds=time.perf_counter() - started,
                mode="ambiguous_company",
            )
        if company["status"] == "unknown" or not company.get("candidate_movie_ids"):
            return ChatResponse(
                answer=f"I couldn't find films from {state.company_name} in our data.",
                movies=[],
                state=state,
                notices=[],
                seconds=time.perf_counter() - started,
                mode="unavailable_company",
            )
        state.company_name = company["name"]
    preferences = [*state.liked_titles, *state.disliked_titles]
    resolved = {}
    missing = []
    for mention in preferences:
        movie_id = runtime.cascade.resolve_seed_movie(mention.title, now, kind=mention.kind)
        if movie_id is None:
            missing.append(mention.title)
        else:
            resolved[mention.title.casefold()] = movie_id
    if missing:
        names = ", ".join(dict.fromkeys(missing))
        liked = ", ".join(item.title for item in state.liked_titles) or "none named"
        disliked = ", ".join(item.title for item in state.disliked_titles) or "none named"
        return ChatResponse(
            answer=(
                f"I understood that you liked {liked} and disliked {disliked}. "
                f"I couldn't find {names} in our data as the named films or series, "
                "so I can't reliably recommend from those preferences."
            ),
            movies=[],
            state=state,
            notices=[],
            seconds=time.perf_counter() - started,
            mode="unavailable_titles",
        )
    ratings = [
        {"movie_id": resolved[item.title.casefold()], "rating": rating, "timestamp": now - 1}
        for items, rating in ((state.liked_titles, 5.0), (state.disliked_titles, 1.0))
        for item in items
    ]
    preview = PreviewRequest(
        timestamp=now,
        ratings=ratings,
        constraints=state.constraints,
        actor_name=state.actor_name,
        company_movie_ids=company["candidate_movie_ids"] if company else None,
        excluded_genres=state.excluded_genres,
        excluded_title_terms=state.excluded_title_terms,
        text=None if ratings else state.semantic_query,
        similar_to_movie_id=state.similar_to_movie_id,
        exclude_watched=True,
        include_estimated_runtime=state.include_estimated_runtime,
        limit=state.limit,
        ordering=state.ordering,
    )
    if company or actor:
        rejected = set()
        for _ in range(21):
            panel = runtime.cascade.recommend(preview, watched=rejected)
            shown_ids = [movie.movie_id for movie in panel.movies]
            if not shown_ids:
                break
            verified = set(shown_ids)
            if company:
                verified &= set(companies.verify_movies(company["company_ids"], shown_ids))
            if actor:
                verified &= set(actors.verify_movies(actor["person_id"], shown_ids))
            mismatch = set(shown_ids) - verified
            if not mismatch:
                break
            rejected.update(mismatch)
        else:
            panel.movies = [movie for movie in panel.movies if movie.movie_id in verified]
            panel.notices.append("Some credits could not be verified.")
    else:
        panel = runtime.cascade.recommend(preview)
    movies = panel.movies
    if not movies:
        answer = "I couldn't find a film that meets all those limits. Try relaxing one of them."
        mode = (
            state.ordering
            if state.ordering != "recommended"
            else "preferences"
            if ratings
            else "similar"
            if state.similar_to_movie_id is not None
            else "actor"
            if state.actor_name
            else "company"
            if state.company_name
            else "content"
            if state.semantic_query
            else "popularity"
        )
    else:
        mode = (
            state.ordering
            if state.ordering != "recommended"
            else "preferences"
            if ratings
            else "similar"
            if state.similar_to_movie_id is not None
            else "actor"
            if state.actor_name
            else "company"
            if state.company_name
            else "content"
            if state.semantic_query
            else "popularity"
        )
        intro = (
            f"I found {len(movies)} of the {state.limit} requested "
            if len(movies) < state.limit
            else f"Here {'is' if len(movies) == 1 else 'are'} {len(movies)} "
        )
        if state.constraints.genres_all:
            intro += " and ".join(state.constraints.genres_all) + (
                " film" if len(movies) == 1 else " films"
            )
        else:
            intro += "film" if len(movies) == 1 else "films"
        if (
            state.constraints.year_min is not None
            and state.constraints.year_min == state.constraints.year_max
        ):
            intro += f" released in {state.constraints.year_min}"
        elif state.constraints.year_min is not None:
            intro += f" from {state.constraints.year_min} onward"
        if (
            state.constraints.year_max is not None
            and state.constraints.year_min != state.constraints.year_max
        ):
            intro += f" through {state.constraints.year_max}"
        if state.constraints.runtime_max is not None:
            intro += f" at most {state.constraints.runtime_max} minutes long"
        if state.constraints.imdb_min is not None and state.constraints.imdb_max is not None:
            intro += (
                f" with IMDb ratings from {state.constraints.imdb_min:g}"
                f" to {state.constraints.imdb_max:g}"
            )
        elif state.constraints.imdb_min is not None:
            intro += f" rated at least {state.constraints.imdb_min:g} on IMDb"
        elif state.constraints.imdb_max is not None:
            intro += f" rated at most {state.constraints.imdb_max:g} on IMDb"
        if state.semantic_query:
            reference = (
                runtime.cascade.metadata[state.similar_to_movie_id]["displayTitle"]
                if state.similar_to_movie_id is not None
                else state.semantic_query
            )
            intro += f", similar to ‘{reference}’"
        if state.actor_name:
            intro += f" featuring {state.actor_name}"
        if state.company_name:
            intro += f" from {state.company_name}"
        if state.excluded_genres:
            intro += ", excluding " + " and ".join(state.excluded_genres)
        if state.excluded_title_terms:
            intro += ", excluding titles containing " + " and ".join(state.excluded_title_terms)
        basis = {
            "content": "I matched their catalog descriptions to your words.",
            "preferences": "I used the liked and disliked titles you named in this conversation.",
            "similar": (
                "I matched shared genres, then used IMDb rating and earlier aggregate popularity."
            ),
            "actor": (
                "I matched the credited cast in our catalog and ordered the films "
                "by earlier positive ratings."
            ),
            "company": (
                "I verified their production-company credits against TMDb, then ordered "
                "eligible catalog films by earlier positive ratings."
            ),
            "popularity": "I ordered them by earlier positive ratings.",
            "imdb_highest": "Ordered by highest catalog IMDb rating.",
            "imdb_lowest": "Ordered by lowest catalog IMDb rating.",
            "newest": "Ordered by release year, newest first.",
            "oldest": "Ordered by release year, oldest first.",
            "shortest": "Ordered by runtime, shortest first.",
            "longest": "Ordered by runtime, longest first.",
            "most_popular": "Ordered by earlier positive-rating count, most first.",
            "least_popular": "Ordered by earlier positive-rating count, fewest first.",
        }[mode]
        answer = intro + ". " + basis + " Ask me to change the limits or about a numbered film."
    return ChatResponse(
        answer=answer,
        movies=movies,
        state=state,
        notices=panel.notices,
        seconds=time.perf_counter() - started,
        mode=mode,
    )
