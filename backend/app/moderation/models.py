"""Database models for content moderation."""

from datetime import datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel

from app.auth.models import utc_now


class ReportStatus(StrEnum):
    PENDING = "pending"
    DISMISSED = "dismissed"
    RESOLVED = "resolved"


class ModerationAction(StrEnum):
    DISMISS = "dismiss"
    HIDE = "hide"


class Report(SQLModel, table=True):
    """A report submitted by a user."""

    id: int | None = Field(default=None, primary_key=True)
    reporter_id: int = Field(foreign_key="user.id", index=True)
    post_id: int | None = Field(default=None, foreign_key="post.id")
    comment_id: int | None = Field(default=None, foreign_key="comment.id")
    reason: str = Field(max_length=500)
    status: ReportStatus = Field(default=ReportStatus.PENDING)
    created_at: datetime = Field(default_factory=utc_now)


class ModerationDecision(SQLModel, table=True):
    """An audit record of a moderator's decision."""

    id: int | None = Field(default=None, primary_key=True)
    report_id: int = Field(foreign_key="report.id", index=True)
    moderator_id: int = Field(foreign_key="user.id")
    action: ModerationAction
    reason: str = Field(max_length=500)
    created_at: datetime = Field(default_factory=utc_now)


class AppealStatus(StrEnum):
    """Current state of an appeal."""

    PENDING = "pending"
    ESCALATED = "escalated"
    UPHELD = "upheld"
    OVERTURNED = "overturned"


class Appeal(SQLModel, table=True):
    """An author's challenge to a moderation decision."""

    id: int | None = Field(default=None, primary_key=True)
    decision_id: int = Field(
        foreign_key="moderationdecision.id",
        unique=True,
        index=True,
    )
    appellant_id: int = Field(foreign_key="user.id", index=True)
    reason: str = Field(max_length=500)
    status: AppealStatus = Field(default=AppealStatus.PENDING)
    created_at: datetime = Field(default_factory=utc_now)


class AppealResolution(SQLModel, table=True):
    """Audit record of an appeal review or escalation."""

    id: int | None = Field(default=None, primary_key=True)
    appeal_id: int = Field(foreign_key="appeal.id", index=True)
    reviewer_id: int = Field(foreign_key="user.id")
    outcome: AppealStatus
    reason: str = Field(max_length=500)
    created_at: datetime = Field(default_factory=utc_now)
