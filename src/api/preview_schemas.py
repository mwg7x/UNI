"""Validated requests and responses for the local cascade tester."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

GENRES = {
    "action",
    "adventure",
    "animation",
    "children",
    "comedy",
    "crime",
    "documentary",
    "drama",
    "fantasy",
    "film-noir",
    "horror",
    "imax",
    "musical",
    "mystery",
    "romance",
    "sci-fi",
    "thriller",
    "war",
    "western",
}
ORDERING = Literal[
    "recommended",
    "least_recommended",
    "imdb_highest",
    "imdb_lowest",
    "newest",
    "oldest",
    "shortest",
    "longest",
    "most_popular",
    "least_popular",
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Constraints(StrictModel):
    year_min: int | None = Field(default=None, ge=0, le=9999)
    year_max: int | None = Field(default=None, ge=0, le=9999)
    runtime_min: int | None = Field(default=None, ge=1)
    runtime_max: int | None = Field(default=None, ge=1)
    imdb_min: float | None = Field(default=None, ge=0, le=10, allow_inf_nan=False)
    imdb_max: float | None = Field(default=None, ge=0, le=10, allow_inf_nan=False)
    genres_all: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def consistent(self):
        for low, high in (
            (self.year_min, self.year_max),
            (self.runtime_min, self.runtime_max),
            (self.imdb_min, self.imdb_max),
        ):
            if low is not None and high is not None and low > high:
                raise ValueError("Minimum must not exceed maximum")
        self.genres_all = sorted({g.strip().casefold() for g in self.genres_all})
        if not set(self.genres_all) <= GENRES:
            raise ValueError("Choose listed genres")
        return self


class RatingEvent(StrictModel):
    movie_id: int = Field(ge=1)
    rating: float = Field(ge=0.5, le=5, multiple_of=0.5, allow_inf_nan=False)
    timestamp: int = Field(gt=0)


class PreviewRequest(StrictModel):
    profile: Literal["cascade"] = "cascade"
    user_id: int | None = Field(default=None, ge=1)
    timestamp: int = Field(gt=0)
    ratings: list[RatingEvent] = Field(default_factory=list, max_length=10000)
    query: str | None = Field(default=None, min_length=1, max_length=4000)
    text: str | None = Field(default=None, min_length=1, max_length=4000)
    similar_to_movie_id: int | None = Field(default=None, ge=1)
    actor_name: str | None = Field(default=None, min_length=1, max_length=120)
    company_movie_ids: list[int] | None = Field(default=None, max_length=87585)
    constraints: Constraints = Field(default_factory=Constraints)
    excluded_genres: list[str] = Field(default_factory=list, max_length=20)
    excluded_title_terms: list[str] = Field(default_factory=list, max_length=10)
    include_estimated_runtime: bool = False
    exclude_watched: bool = True
    limit: int = Field(default=10, ge=1, le=20)
    ordering: ORDERING = "recommended"

    @field_validator("actor_name")
    @classmethod
    def clean_actor_name(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Actor name cannot be blank")
        return value

    @field_validator("excluded_genres")
    @classmethod
    def normalize_exclusions(cls, values):
        values = sorted({v.strip().casefold() for v in values})
        if not set(values) <= GENRES:
            raise ValueError("Choose listed genres")
        return values

    @model_validator(mode="after")
    def consistent(self):
        if set(self.excluded_genres).intersection(self.constraints.genres_all):
            raise ValueError("A genre cannot be both required and excluded")
        if any(r.timestamp >= self.timestamp for r in self.ratings):
            raise ValueError("Ratings must precede the request")
        if any(not term.strip() or len(term) > 100 for term in self.excluded_title_terms):
            raise ValueError("Invalid excluded film title")
        if any(v is not None and not v.strip() for v in (self.query, self.text)):
            raise ValueError("Nonblank text required")
        return self


class MovieCard(StrictModel):
    movie_id: int
    title: str
    year: int | None
    runtime_minutes: int | None
    runtime_imputed: bool = False
    imdb_rating: float | None
    genres: list[str]
    estimated_rating: float | None
    explanation: str | None


class TitleMention(StrictModel):
    title: str = Field(min_length=1, max_length=200)
    kind: Literal["film", "series", "unknown"]

    @field_validator("title")
    @classmethod
    def clean_title(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A mentioned title cannot be blank")
        return value


class RecommendationPanel(StrictModel):
    profile: Literal["cascade"]
    movies: list[MovieCard]
    notices: list[str]
    seconds: float


class PreviewResponse(StrictModel):
    results: list[RecommendationPanel]


class ChatState(StrictModel):
    constraints: Constraints = Field(default_factory=Constraints)
    excluded_genres: list[str] = Field(default_factory=list, max_length=20)
    excluded_title_terms: list[str] = Field(default_factory=list, max_length=10)
    semantic_query: str | None = Field(default=None, max_length=200)
    actor_name: str | None = Field(default=None, max_length=120)
    company_name: str | None = Field(default=None, max_length=120)
    similar_to_movie_id: int | None = Field(default=None, ge=1)
    liked_titles: list[TitleMention] = Field(default_factory=list, max_length=10)
    disliked_titles: list[TitleMention] = Field(default_factory=list, max_length=10)
    include_estimated_runtime: bool = False
    limit: int = Field(default=10, ge=1, le=20)
    ordering: ORDERING = "recommended"

    @model_validator(mode="after")
    def consistent(self):
        self.excluded_genres = sorted({g.strip().casefold() for g in self.excluded_genres})
        if not set(self.excluded_genres) <= GENRES:
            raise ValueError("Choose listed genres")
        if set(self.excluded_genres) & set(self.constraints.genres_all):
            raise ValueError("A genre cannot be both required and excluded")
        if any(not term.strip() or len(term) > 100 for term in self.excluded_title_terms):
            raise ValueError("Invalid excluded film title")
        self.excluded_title_terms = list(
            dict.fromkeys(term.strip() for term in self.excluded_title_terms)
        )
        if self.semantic_query is not None and not self.semantic_query.strip():
            self.semantic_query = None
        if self.actor_name is not None:
            self.actor_name = self.actor_name.strip() or None
        if self.company_name is not None:
            self.company_name = self.company_name.strip() or None
        liked = {item.title.casefold() for item in self.liked_titles}
        disliked = {item.title.casefold() for item in self.disliked_titles}
        if liked & disliked:
            raise ValueError("A title cannot be both liked and disliked")
        return self


class ChatRequest(StrictModel):
    message: str = Field(min_length=1, max_length=500)
    state: ChatState = Field(default_factory=ChatState)
    previous_movie_ids: list[int] = Field(default_factory=list, max_length=20)

    @field_validator("message")
    @classmethod
    def message_nonblank(cls, value):
        if not value.strip():
            raise ValueError("Enter a message")
        return value.strip()


class ChatResponse(StrictModel):
    answer: str
    movies: list[MovieCard]
    state: ChatState
    notices: list[str]
    seconds: float
    mode: Literal[
        "content",
        "similar",
        "actor",
        "unavailable_actor",
        "company",
        "unavailable_company",
        "ambiguous_company",
        "preferences",
        "unavailable_titles",
        "popularity",
        "movie_details",
        "imdb_highest",
        "imdb_lowest",
        "newest",
        "oldest",
        "shortest",
        "longest",
        "most_popular",
        "least_popular",
    ]
