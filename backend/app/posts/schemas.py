"""Request and response schemas for posts and interactions."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.posts.models import Audience


class PostCreate(BaseModel):
    """Information accepted when creating a post."""

    model_config = ConfigDict(extra="forbid")

    body: str = Field(examples=["<p>Hello everyone!</p>"])
    audience: Audience = Field(default=Audience.UNIVERSITY)
    community_id: int | None = Field(default=None, gt=0)


class PostUpdate(PostCreate):
    """Information accepted when editing a post."""


class PostRead(BaseModel):
    """Post information returned to an authorized user."""

    post_id: int
    author_id: int
    author_name: str
    community_id: int | None
    body: str
    audience: Audience
    created_at: datetime
    like_count: int
    comment_count: int
    liked_by_me: bool


class CommentCreate(BaseModel):
    """Information accepted when creating a comment."""

    model_config = ConfigDict(extra="forbid")

    body: str = Field(examples=["Nice post!"])


class CommentRead(BaseModel):
    """Comment information returned to an authorized user."""

    comment_id: int
    post_id: int
    author_id: int
    author_name: str
    body: str
    created_at: datetime


class LikeRead(BaseModel):
    """Result returned after liking or unliking a post."""

    post_id: int
    liked: bool
    like_count: int
