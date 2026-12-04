"""Request and response schemas for moderation."""

from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.moderation.models import ModerationAction, ReportStatus


class ReportCreate(BaseModel):
    """Data required to report a post or comment."""

    model_config = ConfigDict(str_strip_whitespace=True)

    post_id: int | None = Field(default=None, gt=0)
    comment_id: int | None = Field(default=None, gt=0)
    reason: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_target(self) -> Self:
        if (self.post_id is None) == (self.comment_id is None):
            raise ValueError("Exactly one post or comment must be reported.")
        return self


class ReportRead(BaseModel):
    """Report data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    reporter_id: int
    post_id: int | None
    comment_id: int | None
    reason: str
    status: ReportStatus
    created_at: datetime


class DecisionCreate(BaseModel):
    """A moderation decision submitted by a moderator."""

    model_config = ConfigDict(str_strip_whitespace=True)

    action: ModerationAction
    reason: str = Field(min_length=1, max_length=500)


class DecisionRead(BaseModel):
    """Stored moderation decision returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    report_id: int
    moderator_id: int
    action: ModerationAction
    reason: str
    created_at: datetime
