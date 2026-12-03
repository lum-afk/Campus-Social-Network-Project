"""Database table for user accounts."""

from datetime import UTC, datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel


class GlobalRole(StrEnum):
    """The role a user has across the whole university."""

    STUDENT = "student"
    MODERATOR = "moderator"
    ADMIN = "admin"


def utc_now() -> datetime:
    """Return the current time in UTC."""
    return datetime.now(UTC)


class User(SQLModel, table=True):
    """A registered account. Only the password hash is stored, never the password."""

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True, max_length=254)
    display_name: str = Field(max_length=50)
    password_hash: str
    is_verified: bool = Field(default=False)
    verification_token: str | None = Field(default=None, index=True)
    global_role: GlobalRole = Field(default=GlobalRole.STUDENT)
    created_at: datetime = Field(default_factory=utc_now)
