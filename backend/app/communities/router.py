"""Community endpoints: create, list, join, approve members and official status (FR-02)."""

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.auth.models import GlobalRole, User
from app.communities import service
from app.communities.schemas import (
    CommunityCreate,
    CommunityRead,
    MembershipDecision,
    MembershipRead,
    OfficialRequestCreate,
    OfficialRequestDecision,
    OfficialRequestRead,
)
from app.core.database import get_session
from app.core.deps import get_current_user, require_role

router = APIRouter(tags=["communities"])

NOT_LOGGED_IN = {401: {"description": "Not logged in, or the token is invalid or expired"}}
NOT_FOUND = {404: {"description": "Community not found"}}
NOT_ORGANIZER = {403: {"description": "Not an organizer of this community"}}
NOT_ADMIN = {403: {"description": "Not an administrator"}}


@router.post(
    "/communities",
    status_code=201,
    response_model=CommunityRead,
    summary="Create a community",
    responses={
        **NOT_LOGGED_IN,
        409: {"description": "A community with this name already exists"},
        422: {"description": "Invalid name, description or visibility"},
    },
)
def create_community(
    data: CommunityCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Create a community. Any verified user may do this; the creator becomes its organizer."""
    return service.create_community(session, current_user, data)


@router.get(
    "/communities",
    response_model=list[CommunityRead],
    summary="List all communities",
    responses={**NOT_LOGGED_IN},
)
def list_communities(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """List every community so students can find ones to join. Requires login (any role)."""
    return service.list_communities(session)


@router.get(
    "/communities/{community_id}",
    response_model=CommunityRead,
    summary="Get a community",
    responses={**NOT_LOGGED_IN, **NOT_FOUND},
)
def read_community(
    community_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Return one community's public details. Requires login (any role)."""
    return service.get_community_or_404(session, community_id)


@router.post(
    "/communities/{community_id}/memberships",
    status_code=201,
    response_model=MembershipRead,
    summary="Join or ask to join a community",
    responses={
        **NOT_LOGGED_IN,
        **NOT_FOUND,
        409: {"description": "Already a member or already asked to join"},
    },
)
def join_community(
    community_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Join an open community at once (approved), or ask to join a restricted one (pending)."""
    community = service.get_community_or_404(session, community_id)
    membership = service.join_community(session, current_user, community)
    return service.to_membership_read(session, membership)


@router.get(
    "/communities/{community_id}/memberships",
    response_model=list[MembershipRead],
    summary="List members and join requests",
    responses={**NOT_LOGGED_IN, **NOT_ORGANIZER, **NOT_FOUND},
)
def list_memberships(
    community_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """List the community's members and pending requests. Organizers of this community only."""
    community = service.get_community_or_404(session, community_id)
    service.require_organizer(session, current_user, community)
    memberships = service.list_memberships(session, community)
    return [service.to_membership_read(session, membership) for membership in memberships]


@router.patch(
    "/communities/{community_id}/memberships/{user_id}",
    response_model=MembershipRead,
    summary="Approve a join request",
    responses={
        **NOT_LOGGED_IN,
        **NOT_ORGANIZER,
        404: {"description": "Community not found, or no pending request from this user"},
    },
)
def approve_membership(
    community_id: int,
    user_id: int,
    data: MembershipDecision,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Approve a pending join request. Organizers of this community only."""
    community = service.get_community_or_404(session, community_id)
    service.require_organizer(session, current_user, community)
    membership = service.get_pending_membership_or_404(session, community, user_id)
    approved = service.approve_membership(session, membership)
    return service.to_membership_read(session, approved)


@router.delete(
    "/communities/{community_id}/memberships/{user_id}",
    status_code=204,
    summary="Reject a join request",
    responses={
        **NOT_LOGGED_IN,
        **NOT_ORGANIZER,
        404: {"description": "Community not found, or no pending request from this user"},
    },
)
def reject_membership(
    community_id: int,
    user_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Reject a pending join request. Organizers of this community only."""
    community = service.get_community_or_404(session, community_id)
    service.require_organizer(session, current_user, community)
    membership = service.get_pending_membership_or_404(session, community, user_id)
    service.reject_membership(session, membership)


@router.post(
    "/communities/{community_id}/official-requests",
    status_code=201,
    response_model=OfficialRequestRead,
    summary="Request official university status",
    responses={
        **NOT_LOGGED_IN,
        **NOT_ORGANIZER,
        **NOT_FOUND,
        409: {"description": "Already official, or a request is already waiting"},
    },
)
def request_official_status(
    community_id: int,
    data: OfficialRequestCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Ask an administrator to make this community official. Organizers of this community only."""
    community = service.get_community_or_404(session, community_id)
    service.require_organizer(session, current_user, community)
    return service.request_official_status(session, current_user, community, data.reason)


@router.get(
    "/official-requests",
    response_model=list[OfficialRequestRead],
    summary="List waiting official status requests",
    responses={**NOT_LOGGED_IN, **NOT_ADMIN},
)
def list_official_requests(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """List official status requests that wait for a decision. Administrators only."""
    require_role(current_user, GlobalRole.ADMIN)
    return service.list_pending_official_requests(session)


@router.patch(
    "/official-requests/{request_id}",
    response_model=OfficialRequestRead,
    summary="Approve or reject an official status request",
    responses={
        **NOT_LOGGED_IN,
        **NOT_ADMIN,
        404: {"description": "Official request not found"},
        409: {"description": "The request has already been decided"},
    },
)
def decide_official_request(
    request_id: int,
    data: OfficialRequestDecision,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Approve or reject a request. Approving makes the community official. Administrators only."""
    require_role(current_user, GlobalRole.ADMIN)
    request = service.get_official_request_or_404(session, request_id)
    return service.decide_official_request(session, current_user, request, data.status)
