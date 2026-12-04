"""Database tables for posts, comments and likes (FR-03, FR-05, FR-06)."""

from datetime import datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel

from app.auth.models import utc_now


class Audience(StrEnum):
    """Defines who is allowed to view a post."""

    UNIVERSITY = "university"
    COMMUNITY = "community"


class ContentStatus(StrEnum):
    """Defines the current visibility status of content."""

    PUBLISHED = "published"
    HIDDEN = "hidden"
    DELETED = "deleted"


class Post(SQLModel, table=True):
    """A rich-text post published by a verified student."""

    id: int | None = Field(default=None, primary_key=True)
    author_id: int = Field(foreign_key="user.id", index=True)
    community_id: int | None = Field(default=None, foreign_key="community.id", index=True)
    body: str
    audience: Audience = Field(default=Audience.UNIVERSITY)
    status: ContentStatus = Field(default=ContentStatus.PUBLISHED)
    created_at: datetime = Field(default_factory=utc_now)


class Comment(SQLModel, table=True):
    """A plain-text comment belonging to a post."""

    id: int | None = Field(default=None, primary_key=True)
    post_id: int = Field(foreign_key="post.id", index=True)
    author_id: int = Field(foreign_key="user.id")
    body: str = Field(max_length=500)
    status: ContentStatus = Field(default=ContentStatus.PUBLISHED)
    created_at: datetime = Field(default_factory=utc_now)


class Like(SQLModel, table=True):
    """Records one like per user per post."""

    user_id: int = Field(foreign_key="user.id", primary_key=True)
    post_id: int = Field(foreign_key="post.id", primary_key=True)
