"""Poster-led discovery and the local movie recommendation chat."""

import html
import json
import re
import time

import requests
import streamlit as st

from src.common.config import ROOT, APIConfig, load_config
from src.ui.client import call

CONFIG = load_config(ROOT / "configs/api.yaml", APIConfig)
POSTER_BASE = f"http://{CONFIG.host}:{CONFIG.poster_port}"
WATCHLIST = ROOT / ".cache/ui_preview/watchlist.json"
GENRES = ["All films", "Action", "Comedy", "Sci-Fi", "Thriller", "Animation", "Drama"]
MODE_LABELS = {
    "content": "Content similarity",
    "similar": "Shared genres and IMDb rating",
    "company": "Verified production company",
    "preferences": "Your likes and dislikes",
    "popularity": "Popular in the catalog",
    "imdb_highest": "Highest IMDb rating",
    "imdb_lowest": "Lowest IMDb rating",
    "newest": "Newest first",
    "oldest": "Oldest first",
    "shortest": "Shortest first",
    "longest": "Longest first",
    "most_popular": "Most popular",
    "least_popular": "Least popular",
}

st.set_page_config(page_title="UNI — Find your next film", page_icon="🎬", layout="wide")
st.markdown(
    f"<style>{(ROOT / 'src/ui/cinema.css').read_text(encoding='utf-8')}</style>",
    unsafe_allow_html=True,
)


def escape(value):
    return html.escape(str(value or ""), quote=True)


def film_title(movie):
    title = re.sub(r"\s*\(\d{4}\)$", "", movie["title"]).split(" (")[0]
    match = re.fullmatch(r"(.+), (The|A|An)", title)
    return f"{match[2]} {match[1]}" if match else title


def facts(movie):
    parts = []
    if movie.get("imdb_rating") is not None:
        parts.append(f'<span class="rating">IMDb {movie["imdb_rating"]:g}</span>')
    if movie.get("year"):
        parts.append(str(movie["year"]))
    if movie.get("runtime_minutes"):
        estimate = " (est.)" if movie.get("runtime_imputed") else ""
        parts.append(f"{movie['runtime_minutes']} min{estimate}")
    return '<span class="dot">·</span>'.join(parts)


@st.cache_data(ttl=60, show_spinner=False)
def posters_available():
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.get(POSTER_BASE + "/health", timeout=2)
            return response.ok and response.json().get("ready") is True
    except (requests.RequestException, ValueError):
        return False


@st.cache_data(ttl=600, show_spinner=False)
def metadata(movie_id):
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.get(f"{POSTER_BASE}/metadata/{movie_id}", timeout=(3, 20))
            return response.json() if response.ok else {}
    except (requests.RequestException, ValueError):
        return {}


@st.cache_data(ttl=300, show_spinner=False)
def recommendations(genre="All films", ordering="most_popular", limit=6, year_min=None):
    constraints = {} if genre == "All films" else {"genres_all": [genre]}
    if year_min:
        constraints["year_min"] = year_min
    return call(
        "POST",
        "/recommend",
        data={
            "timestamp": int(time.time()),
            "limit": limit,
            "ordering": ordering,
            "constraints": constraints,
        },
    )["results"][0]["movies"]


def initial_saved():
    try:
        data = json.loads(WATCHLIST.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


for key, default in {
    "navigation": "Discover",
    "saved": initial_saved(),
    "selected_movie": None,
    "chat_state": {},
    "chat_messages": [],
    "chat_movie_ids": [],
    "pending_prompt": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


def save_movie(movie):
    saved = dict(st.session_state.saved)
    movie_id = str(movie["movie_id"])
    if movie_id in saved:
        saved.pop(movie_id)
    else:
        saved[movie_id] = movie
    WATCHLIST.parent.mkdir(parents=True, exist_ok=True)
    temporary = WATCHLIST.with_suffix(".tmp")
    temporary.write_text(json.dumps(saved), encoding="utf-8")
    temporary.replace(WATCHLIST)
    st.session_state.saved = saved


def open_movie(movie):
    st.session_state.selected_movie = movie


def back_to_browse():
    st.session_state.selected_movie = None
    st.session_state.movie_search = ""


def go_chat(prompt=None):
    st.session_state.navigation = "For you"
    st.session_state.selected_movie = None
    st.session_state.movie_search = ""
    if prompt:
        st.session_state.pending_prompt = prompt


def reset_conversation():
    st.session_state.chat_state = {}
    st.session_state.chat_messages = []
    st.session_state.chat_movie_ids = []


def movie_grid(movies, key, *, grid=False):
    if not movies:
        st.info("No films match these choices. Try a different genre or a broader search.")
        return
    batches = [movies[i : i + 6] for i in range(0, len(movies), 6)] if grid else [movies[:6]]
    for batch_number, batch in enumerate(batches):
        with st.container(key=f"rail_{key}_{batch_number}"):
            columns = st.columns(6, gap="small")
            for index, movie in enumerate(batch):
                title = film_title(movie)
                with columns[index], st.container(key=f"tile_{key}_{movie['movie_id']}"):
                    image = (
                        f'<img src="{POSTER_BASE}/poster/{int(movie["movie_id"])}" '
                        f'alt="{escape(title)} poster" loading="lazy">'
                        if show_posters
                        else '<span class="art-fallback">Artwork unavailable</span>'
                    )
                    saved = (
                        '<span class="saved-mark">IN MY LIST</span>'
                        if (str(movie["movie_id"]) in st.session_state.saved)
                        else ""
                    )
                    st.markdown(
                        f'<div class="film-tile"><div class="poster-art">{image}{saved}</div>'
                        f'<div class="tile-title">{escape(title)}</div>'
                        f'<div class="tile-meta">{facts(movie)}</div></div>',
                        unsafe_allow_html=True,
                    )
                    st.button(
                        f"View {title}",
                        key=f"open_{key}_{movie['movie_id']}",
                        on_click=open_movie,
                        args=(movie,),
                        use_container_width=True,
                    )


def section(title, subtitle=None):
    st.markdown(
        f'<div class="section-heading"><h2>{escape(title)}</h2>'
        f"<span>{escape(subtitle)}</span></div>",
        unsafe_allow_html=True,
    )


def feature(movie, *, detail=False):
    title = film_title(movie)
    info = metadata(movie["movie_id"]) if show_posters else {}
    overview = info.get("overview") or (
        "Explore this film, save it for later, or find something with a similar feel."
    )
    if not detail and len(overview) > 245:
        overview = overview[:242].rsplit(" ", 1)[0] + "…"
    backdrop = f"{POSTER_BASE}/backdrop/{int(movie['movie_id'])}" if show_posters else ""
    st.markdown(
        f"<style>.st-key-feature {{background-image:linear-gradient(90deg,"
        f"rgba(12,13,16,.97) 0%,rgba(12,13,16,.82) 28%,rgba(12,13,16,.12) 75%),"
        f'linear-gradient(0deg,#0c0d10 0%,transparent 48%),url("{backdrop}");}}</style>',
        unsafe_allow_html=True,
    )
    with st.container(key="feature"):
        st.markdown(
            f'<div class="feature-copy"><h1>{escape(title)}</h1>'
            f'<div class="feature-facts">{facts(movie)}'
            f'<span class="genres">{escape(" / ".join(movie.get("genres", [])[:3]))}</span></div>'
            f"<p>{escape(overview)}</p></div>",
            unsafe_allow_html=True,
        )
        with st.container(key="feature_actions"):
            primary, secondary, _ = st.columns([1.2, 1.1, 3.4])
            with primary:
                st.button(
                    "Find similar",
                    icon=":material/auto_awesome:",
                    type="primary",
                    on_click=go_chat,
                    args=(f"Recommend six films like {title}",),
                    use_container_width=True,
                )
            with secondary:
                if detail:
                    is_saved = str(movie["movie_id"]) in st.session_state.saved
                    st.button(
                        "Remove from list" if is_saved else "Add to my list",
                        icon=":material/check:" if is_saved else ":material/add:",
                        on_click=save_movie,
                        args=(movie,),
                        use_container_width=True,
                    )
                else:
                    st.button(
                        "More info",
                        icon=":material/info:",
                        on_click=open_movie,
                        args=(movie,),
                        use_container_width=True,
                    )


def chat_page():
    with st.container(key="chat_intro"):
        st.markdown(
            '<h1 class="page-title">A good film starts with you.</h1>'
            '<p class="page-subtitle">A mood. A favorite. An oddly specific request.'
            " Tell us what you’re looking for.</p>",
            unsafe_allow_html=True,
        )
        suggestions = st.columns(3)
        for column, label, prompt in zip(
            suggestions,
            ["A sci-fi night", "Something under 90 min", "The highest-rated films"],
            [
                "Recommend six science fiction films with an IMDb rating above 7",
                "Show me six films under 90 minutes",
                "Give me the six highest IMDb rated films",
            ],
            strict=True,
        ):
            column.button(label, on_click=go_chat, args=(prompt,), use_container_width=True)
    if st.session_state.chat_messages:
        st.button(
            "Start a new conversation", on_click=reset_conversation, icon=":material/refresh:"
        )
    for index, message in enumerate(st.session_state.chat_messages):
        if message["role"] == "user":
            st.markdown(
                f'<div class="user-request">{escape(message["text"])}</div>', unsafe_allow_html=True
            )
        else:
            st.write(message["text"])
            if message.get("movies"):
                section("Your recommendations", MODE_LABELS.get(message.get("mode"), ""))
                movie_grid(message["movies"], f"chat{index}", grid=True)
            for notice in message.get("notices", []):
                st.caption(notice)
    prompt = st.chat_input("Try: Six thrillers after 2010, no horror…", key="film_prompt")
    pending = st.session_state.pop("pending_prompt", None)
    if prompt or pending:
        prompt = prompt or pending
        try:
            with st.spinner("Finding films for you…"):
                result = call(
                    "POST",
                    "/chat",
                    data={
                        "message": prompt,
                        "state": st.session_state.chat_state,
                        "previous_movie_ids": st.session_state.chat_movie_ids,
                    },
                )
            st.session_state.chat_state = result["state"]
            if result["movies"]:
                st.session_state.chat_movie_ids = [m["movie_id"] for m in result["movies"]]
            st.session_state.chat_messages.extend(
                [
                    {"role": "user", "text": prompt},
                    {
                        "role": "assistant",
                        "text": result["answer"],
                        "movies": result["movies"],
                        "notices": result["notices"],
                        "mode": result["mode"],
                    },
                ]
            )
        except RuntimeError as error:
            st.error(str(error))
            st.caption("Your conversation is kept. Try the request again below.")
        else:
            st.rerun()


show_posters = posters_available()
with st.container(key="topnav"):
    brand, navigation, search, profile = st.columns([1.2, 2.7, 2.4, 0.35], gap="medium")
    brand.markdown('<div class="brand">UNI<span>MOVIES</span></div>', unsafe_allow_html=True)
    navigation.segmented_control(
        "Navigation",
        ["Discover", "For you", "My list"],
        key="navigation",
        label_visibility="collapsed",
        on_change=back_to_browse,
    )
    search_query = search.text_input(
        "Search movies",
        placeholder="Search films…",
        icon=":material/search:",
        label_visibility="collapsed",
        key="movie_search",
    )
    profile.markdown('<div class="profile">M</div>', unsafe_allow_html=True)

try:
    if st.session_state.selected_movie is not None:
        movie = st.session_state.selected_movie
        st.button("Back to browsing", icon=":material/arrow_back:", on_click=back_to_browse)
        feature(movie, detail=True)
        section("Explore the same genre", "More to discover")
        same_genre = recommendations((movie.get("genres") or ["All films"])[0], limit=12)
        movie_grid([m for m in same_genre if m["movie_id"] != movie["movie_id"]], "related")
    elif search_query.strip():
        section(f"Results for “{search_query.strip()}”", "From your movie catalog")
        found = call("GET", "/catalog/search", params={"q": search_query.strip(), "limit": 30})
        movie_grid(found["movies"], "search", grid=True)
    elif st.session_state.navigation == "My list":
        st.markdown(
            '<h1 class="page-title">Good films. Saved for later.</h1>', unsafe_allow_html=True
        )
        st.caption("Your list is saved on this computer. Open a film to add or remove it.")
        if st.session_state.saved:
            movie_grid(list(st.session_state.saved.values()), "saved", grid=True)
        else:
            with st.container(key="empty_list"):
                st.markdown("### Your next movie night starts here.")
                st.write(
                    "Open a film and choose ‘Add to my list’. Your picks will be waiting here."
                )
                st.button("Find something for me", type="primary", on_click=go_chat)
    elif st.session_state.navigation == "For you":
        chat_page()
    else:
        popular = recommendations(limit=12)
        featured = next((movie for movie in popular if movie["movie_id"] == 2571), popular[0])
        feature(featured)
        with st.container(key="browse_heading"):
            st.markdown(
                "<h2>Make tonight a movie night.</h2>"
                "<p>Find a new favorite, or let us help you choose.</p>",
                unsafe_allow_html=True,
            )
        filter_genre, filter_order = st.columns([4.5, 1.2])
        genre = (
            filter_genre.pills(
                "Browse by genre", GENRES, default="All films", label_visibility="collapsed"
            )
            or "All films"
        )
        order_label = filter_order.selectbox(
            "Sort films",
            ["Popular picks", "Top IMDb rated", "Newest first"],
            label_visibility="collapsed",
        )
        ordering = {
            "Popular picks": "most_popular",
            "Top IMDb rated": "imdb_highest",
            "Newest first": "newest",
        }[order_label]
        section(
            "Popular picks" if genre == "All films" else f"Your {genre.lower()} lineup",
            "Based on catalog ratings" if ordering == "most_popular" else order_label,
        )
        movie_grid(recommendations(genre, ordering, limit=6), "popular")
        if genre == "All films":
            section("A little out of this world", "Science fiction worth a night in")
            movie_grid(recommendations("Sci-Fi", limit=6), "scifi")
            section("Big stories. Bigger feelings.", "Drama favorites")
            movie_grid(recommendations("Drama", limit=6), "drama")
        else:
            section(f"More {genre.lower()} to explore", "Released since 2010")
            movie_grid(recommendations(genre, limit=6, year_min=2010), "more")
        with st.container(key="recommend_banner"):
            banner_text, banner_button = st.columns([3, 1])
            banner_text.markdown(
                "### Less scrolling. More ‘that’s the one’.\n"
                "Tell us what you love. We’ll find the films."
            )
            banner_button.button(
                "Find my next film",
                type="primary",
                on_click=go_chat,
                icon=":material/auto_awesome:",
                use_container_width=True,
            )
except RuntimeError as error:
    st.error(str(error))
    if st.button("Try again", type="primary"):
        st.rerun()

with st.container(key="footer"):
    footer_brand, attribution = st.columns([1, 4])
    footer_brand.markdown('<div class="footer-brand">UNI MOVIES</div>', unsafe_allow_html=True)
    if show_posters:
        attribution.caption(
            "This product uses the TMDB API but is not endorsed or certified by TMDB."
        )
        attribution.image(str(ROOT / "assets/tmdb_logo.svg"), width=65)
    attribution.caption("Discover films from the local catalog. UNI does not stream movies.")
