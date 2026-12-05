"""C1 HTTP and WebSocket gateway: creates the Sila API and connects every feature."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app import health
from app.ai.router import router as ai_router
from app.auth.router import router as auth_router
from app.communities.router import router as communities_router
from app.core.database import create_tables
from app.core.errors import server_error_handler, validation_error_handler
from app.drafts.router import router as drafts_router
from app.drafts.ws import router as drafts_ws_router
from app.moderation.router import router as moderation_router
from app.posts.router import router as posts_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Code before `yield` runs once when the server starts."""
    create_tables()
    yield


app = FastAPI(
    title="Sila API",
    description="Private social network for one university (AI1220 Assignment 2).",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_exception_handler(RequestValidationError, validation_error_handler)
app.add_exception_handler(Exception, server_error_handler)

# Every feature adds its router here with the same /api/v1 prefix (one line each).
app.include_router(health.router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(communities_router, prefix="/api/v1")
app.include_router(posts_router, prefix="/api/v1")
app.include_router(moderation_router, prefix="/api/v1")

app.include_router(ai_router, prefix="/api/v1")
app.include_router(drafts_router, prefix="/api/v1")
app.include_router(drafts_ws_router, prefix="/api/v1")
