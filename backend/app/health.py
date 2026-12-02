"""Health check: shows that the backend and its database are working.

This endpoint is also the example to copy: every endpoint in Sila has a
summary, a docstring, a response model with an example, and its error responses,
so that docs/openapi.json is complete.
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlmodel import Session, text

from app.core.database import get_session

router = APIRouter(tags=["health"])


class HealthOut(BaseModel):
    """The health check result."""

    status: str = Field(examples=["ok"], description="'ok' when the backend is running.")
    database: str = Field(examples=["ok"], description="'ok' when the database answered a query.")


@router.get(
    "/health",
    response_model=HealthOut,
    summary="Check that the backend and database work",
    responses={500: {"description": "The database could not be reached"}},
)
def health(session: Session = Depends(get_session)) -> HealthOut:
    """Run a tiny real query, so a success proves the database connection works.

    Required role: none (anyone may call it).
    """
    session.exec(text("SELECT 1"))
    return HealthOut(status="ok", database="ok")
