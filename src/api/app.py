"""Local testing preview only; later final-system acceptance remains separate."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.concurrency import run_in_threadpool

from src.api.preview_runtime import PreviewBusyError, PreviewRuntime
from src.api.preview_schemas import ChatRequest, ChatResponse, PreviewRequest, PreviewResponse

LOGGER = logging.getLogger(__name__)


def create_app(runtime=None):
    engine = runtime or PreviewRuntime()

    @asynccontextmanager
    async def lifespan(app):
        await run_in_threadpool(engine.initialize)
        app.state.runtime = engine
        yield
        await run_in_threadpool(engine.close)

    app = FastAPI(
        title="Movie recommender test preview",
        version="0.9.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )

    @app.get("/api/v1/health")
    async def health():
        policy = getattr(app.state, "network_policy", None)
        return {**engine.status(), "loopback_only": policy is not None}

    @app.get("/api/v1/catalog/search")
    def search(
        q: str = Query(min_length=1, max_length=200), limit: int = Query(default=15, ge=1, le=30)
    ):
        if not q.strip():
            raise HTTPException(422, "Enter a movie title.")
        try:
            return {"movies": engine.search(q.strip(), limit)}
        except PreviewBusyError as error:
            raise HTTPException(409, str(error)) from error

    @app.get("/api/v1/users/{user_id}/history")
    def history(user_id: int, limit: int = Query(default=10, ge=1, le=50)):
        if user_id < 1:
            raise HTTPException(422, "Use a positive user number.")
        try:
            return {"ratings": engine.history(user_id, limit)}
        except PreviewBusyError as error:
            raise HTTPException(409, str(error)) from error

    @app.get("/api/v1/catalog/movies/{movie_id}")
    def movie(movie_id: int):
        try:
            return engine.movie(movie_id)
        except ValueError as error:
            raise HTTPException(404, str(error)) from error

    @app.post("/api/v1/recommend", response_model=PreviewResponse)
    def recommend(payload: PreviewRequest):
        try:
            return engine.recommend(payload)
        except PreviewBusyError as error:
            raise HTTPException(409, str(error)) from error
        except ValueError as error:
            raise HTTPException(422, "Check your movie choices, ratings and filters.") from error
        except (RuntimeError, AssertionError, OSError) as error:
            LOGGER.exception("Local recommendation could not complete")
            raise HTTPException(
                503,
                "The selected model could not complete this request. "
                "Try again or restart the test screen.",
            ) from error

    @app.post("/api/v1/chat", response_model=ChatResponse)
    def chat(payload: ChatRequest):
        try:
            return engine.chat(payload)
        except PreviewBusyError as error:
            raise HTTPException(409, str(error)) from error
        except ValueError as error:
            raise HTTPException(
                422, "I couldn't apply that request. Please rephrase it."
            ) from error
        except (RuntimeError, AssertionError, OSError) as error:
            LOGGER.exception("Local conversation could not complete")
            raise HTTPException(503, str(error)) from error

    return app


app = create_app()
