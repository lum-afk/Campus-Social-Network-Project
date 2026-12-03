"""Request and response shapes for the community endpoints (FR-02)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.communities.models import CommunityRole, MembershipStatus, RequestStatus, Visibility


class CommunityCreate(BaseModel):
    """What a student sends to create a community."""

    name: str = Field(min_length=3, max_length=60, examples=["Chess Club"])
    description: str = Field(default="", max_length=500, examples=["Weekly games in the library."])
    visibility: Visibility = Field(default=Visibility.OPEN, examples=["restricted"])


class CommunityRead(BaseModel):
    """Public details of a community."""

    id: int = Field(examples=[1])
    name: str = Field(examples=["Chess Club"])
    description: str = Field(examples=["Weekly games in the library."])
    visibility: Visibility = Field(examples=["restricted"])
    is_official: bool = Field(examples=[False])
    creator_id: int = Field(examples=[1])
    created_at: datetime


class MembershipRead(BaseModel):
    """One user's membership in a community, with their name so organizers know who it is."""

    user_id: int = Field(examples=[2])
    display_name: str = Field(examples=["Omar"])
    community_id: int = Field(examples=[1])
    role: CommunityRole = Field(examples=["member"])
    status: MembershipStatus = Field(examples=["pending"])


class MembershipDecision(BaseModel):
    """An organizer's approval of a pending join request. Rejecting uses DELETE instead."""

    status: Literal["approved"] = Field(examples=["approved"])


class OfficialRequestCreate(BaseModel):
    """Why an organizer wants official university status."""

    reason: str = Field(
        min_length=1, max_length=500, examples=["We run the university chess tournament."]
    )


class OfficialRequestRead(BaseModel):
    """An official status request and, once decided, the admin's decision."""

    id: int = Field(examples=[1])
    community_id: int = Field(examples=[1])
    requester_id: int = Field(examples=[1])
    reviewer_id: int | None = Field(examples=[None])
    reason: str = Field(examples=["We run the university chess tournament."])
    status: RequestStatus = Field(examples=["pending"])
    created_at: datetime
    decided_at: datetime | None = Field(examples=[None])


class OfficialRequestDecision(BaseModel):
    """An admin's decision on an official status request."""

    status: Literal["approved", "rejected"] = Field(examples=["approved"])
