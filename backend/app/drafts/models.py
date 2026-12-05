"""Database table for shared announcement drafts (FR-04)."""

from datetime import datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel

from app.auth.models import utc_now


class DraftStatus(StrEnum):
    """A draft is edited until it is published; after that it is read-only."""

    EDITING = "editing"
    PUBLISHED = "published"


class Draft(SQLModel, table=True):
    """An announcement that the organizers of one community write together.

    version starts at 1 and goes up by 1 with every successful save. A save must
    name the version it started from, so an outdated save can never overwrite a newer one.
    """

    id: int | None = Field(default=None, primary_key=True)
    community_id: int = Field(foreign_key="community.id", index=True)
    owner_id: int = Field(foreign_key="user.id")
    title: str = Field(max_length=100)
    body: str = Field(default="")  # cleaned rich-text HTML
    version: int = Field(default=1)
    status: DraftStatus = Field(default=DraftStatus.EDITING)
    # The post created when the draft was published. Unique: one draft makes at most one post.
    published_post_id: int | None = Field(default=None, foreign_key="post.id", unique=True)
    updated_at: datetime = Field(default_factory=utc_now)
