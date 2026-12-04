"""Request and response schemas for moderation."""

from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.moderation.models import AppealStatus, ModerationAction, ReportStatus


class AppealCreate(BaseModel):
    """Request to appeal a moderation decision."""

    decision_id: int = Field(gt=0)
    reason: str = Field(min_length=1, max_length=500)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Reason cannot be empty.")
        return value


class AppealRead(BaseModel):
    """Appeal returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    decision_id: int
    appellant_id: int
    reason: str
    status: AppealStatus
    created_at: datetime


class AppealReviewCreate(BaseModel):
    """Request to review or escalate an appeal."""

    outcome: AppealStatus
    reason: str = Field(min_length=1, max_length=500)

    @field_validator("outcome")
    @classmethod
    def validate_outcome(cls, value: AppealStatus):
        if value == AppealStatus.PENDING:
            raise ValueError("Invalid review outcome.")
        return value

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Reason cannot be empty.")
        return value


class AppealResolutionRead(BaseModel):
    """Recorded appeal review returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    appeal_id: int
    reviewer_id: int
    outcome: AppealStatus
    reason: str
    created_at: datetime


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
