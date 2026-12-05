"""Request and response shapes for drafts, over REST and the WebSocket (FR-04)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.drafts.models import DraftStatus
from app.posts.models import Audience


class DraftCreate(BaseModel):
    """Start a new draft in a community you organize."""

    model_config = ConfigDict(str_strip_whitespace=True)

    community_id: int = Field(gt=0, examples=[3])
    title: str = Field(min_length=1, max_length=100, examples=["Spring robotics fair"])


class DraftRead(BaseModel):
    """A draft as organizers see it."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(examples=[42])
    community_id: int = Field(examples=[3])
    owner_id: int = Field(examples=[7])
    title: str = Field(examples=["Spring robotics fair"])
    body: str = Field(examples=["<p>Club meeting at 4 pm.</p>"])
    version: int = Field(examples=[7])
    status: DraftStatus = Field(examples=["editing"])
    published_post_id: int | None = Field(examples=[None])
    updated_at: datetime


class DraftPublish(BaseModel):
    """Publish a draft as a post. version is the version you reviewed."""

    version: int = Field(ge=1, examples=[8])
    audience: Audience = Field(default=Audience.COMMUNITY, examples=["community"])


class DraftPublishResult(BaseModel):
    """The post created from a draft."""

    draft_id: int = Field(examples=[42])
    post_id: int = Field(examples=[118])
    status: DraftStatus = Field(examples=["published"])


class OrganizedCommunity(BaseModel):
    """A community where you are an approved organizer, so you may start drafts there."""

    id: int = Field(examples=[3])
    name: str = Field(examples=["Robotics Club"])


class DraftSaveMessage(BaseModel):
    """The one message a client sends over the WebSocket (see docs/websocket.md)."""

    type: Literal["draft.save"]
    version: int = Field(ge=1)
    # A generous cap on the raw HTML; the 2,000 visible-character limit is checked after cleaning.
    body: str = Field(max_length=50_000)
