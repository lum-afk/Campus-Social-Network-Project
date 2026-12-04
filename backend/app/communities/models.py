"""Database tables for communities, memberships and official status requests (FR-02)."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel

from app.auth.models import utc_now


class Visibility(StrEnum):
    """Open communities can be joined at once; restricted ones need organizer approval."""

    OPEN = "open"
    RESTRICTED = "restricted"


class CommunityRole(StrEnum):
    """A user's role inside one community."""

    MEMBER = "member"
    ORGANIZER = "organizer"


class MembershipStatus(StrEnum):
    """Whether a membership has been accepted yet."""

    PENDING = "pending"
    APPROVED = "approved"


class RequestStatus(StrEnum):
    """The state of an official status request."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Community(SQLModel, table=True):
    """A student community. The creator becomes its first organizer."""

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True, max_length=60)
    description: str = Field(default="", max_length=500)
    visibility: Visibility = Field(default=Visibility.OPEN)
    is_official: bool = Field(default=False)
    creator_id: int = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=utc_now)


class Membership(SQLModel, table=True):
    """Links a user to a community with a role and a status. One per user per community."""

    __table_args__ = (UniqueConstraint("user_id", "community_id"),)

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    community_id: int = Field(foreign_key="community.id", index=True)
    role: CommunityRole = Field(default=CommunityRole.MEMBER)
    status: MembershipStatus = Field(default=MembershipStatus.PENDING)
    created_at: datetime = Field(default_factory=utc_now)


class OfficialRequest(SQLModel, table=True):
    """An organizer's request for official university status, decided by an admin."""

    id: int | None = Field(default=None, primary_key=True)
    community_id: int = Field(foreign_key="community.id", index=True)
    requester_id: int = Field(foreign_key="user.id")
    reviewer_id: int | None = Field(default=None, foreign_key="user.id")
    reason: str = Field(max_length=500)
    status: RequestStatus = Field(default=RequestStatus.PENDING)
    created_at: datetime = Field(default_factory=utc_now)
    decided_at: datetime | None = Field(default=None)
