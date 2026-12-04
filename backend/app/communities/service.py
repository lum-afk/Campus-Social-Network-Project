"""Rules for communities, memberships and official status (FR-02).

is_approved_member, is_organizer and can_view_community_content are shared
helpers that other features reuse (blueprint Section 9).
"""

from fastapi import HTTPException
from sqlmodel import Session, func, select

from app.auth.models import User, utc_now
from app.communities.models import (
    Community,
    CommunityRole,
    Membership,
    MembershipStatus,
    OfficialRequest,
    RequestStatus,
    Visibility,
)
from app.communities.schemas import CommunityCreate, MembershipRead


def get_membership(session: Session, user_id: int, community_id: int) -> Membership | None:
    """Return the user's membership in the community, or None."""
    query = select(Membership).where(
        Membership.user_id == user_id, Membership.community_id == community_id
    )
    return session.exec(query).first()


def is_approved_member(session: Session, user_id: int, community_id: int) -> bool:
    """Return True if the user is an approved member or organizer of the community."""
    membership = get_membership(session, user_id, community_id)
    return membership is not None and membership.status == MembershipStatus.APPROVED


def is_organizer(session: Session, user_id: int, community_id: int) -> bool:
    """Return True if the user is an approved organizer of the community."""
    membership = get_membership(session, user_id, community_id)
    return (
        membership is not None
        and membership.status == MembershipStatus.APPROVED
        and membership.role == CommunityRole.ORGANIZER
    )


def can_view_community_content(session: Session, user_id: int, community: Community) -> bool:
    """Return True if the user may see the community's content.

    Open communities: every verified user. Restricted communities: approved members only.
    """
    if community.visibility == Visibility.OPEN:
        return True
    return is_approved_member(session, user_id, community.id)


def get_community_or_404(session: Session, community_id: int) -> Community:
    """Return the community, or answer 404 if it does not exist."""
    community = session.get(Community, community_id)
    if community is None:
        raise HTTPException(status_code=404, detail="Community not found.")
    return community


def list_communities(session: Session) -> list[Community]:
    """Return every community, sorted by name, so students can find ones to join."""
    return list(session.exec(select(Community).order_by(Community.name)).all())


def create_community(session: Session, user: User, data: CommunityCreate) -> Community:
    """Create a community and make its creator an approved organizer, in one transaction."""
    name = data.name.strip()
    if len(name) < 3:
        raise HTTPException(
            status_code=422, detail="Community name must have at least 3 characters."
        )
    same_name = select(Community).where(func.lower(Community.name) == name.lower())
    if session.exec(same_name).first() is not None:
        raise HTTPException(status_code=409, detail="A community with this name already exists.")

    community = Community(
        name=name,
        description=data.description.strip(),
        visibility=data.visibility,
        creator_id=user.id,
    )
    session.add(community)
    session.flush()
    session.add(
        Membership(
            user_id=user.id,
            community_id=community.id,
            role=CommunityRole.ORGANIZER,
            status=MembershipStatus.APPROVED,
        )
    )
    session.commit()
    session.refresh(community)
    return community


def join_community(session: Session, user: User, community: Community) -> Membership:
    """Join an open community at once, or ask to join a restricted one (pending)."""
    if get_membership(session, user.id, community.id) is not None:
        raise HTTPException(
            status_code=409, detail="You are already a member or have already asked to join."
        )
    if community.visibility == Visibility.OPEN:
        status = MembershipStatus.APPROVED
    else:
        status = MembershipStatus.PENDING

    membership = Membership(user_id=user.id, community_id=community.id, status=status)
    session.add(membership)
    session.commit()
    session.refresh(membership)
    return membership


def require_organizer(session: Session, user: User, community: Community) -> None:
    """Answer 403 unless the user is an organizer of this community."""
    if not is_organizer(session, user.id, community.id):
        raise HTTPException(
            status_code=403, detail="Only an organizer of this community can do this."
        )


def to_membership_read(session: Session, membership: Membership) -> MembershipRead:
    """Add the member's display name, so organizers can see who is asking to join."""
    member = session.get(User, membership.user_id)
    return MembershipRead(
        user_id=membership.user_id,
        display_name=member.display_name,
        community_id=membership.community_id,
        role=membership.role,
        status=membership.status,
    )


def list_memberships(session: Session, community: Community) -> list[Membership]:
    """Return every membership of the community, pending requests first."""
    query = (
        select(Membership)
        .where(Membership.community_id == community.id)
        .order_by(Membership.status.desc(), Membership.id)
    )
    return list(session.exec(query).all())


def get_pending_membership_or_404(
    session: Session, community: Community, user_id: int
) -> Membership:
    """Return the user's pending join request, or answer 404."""
    membership = get_membership(session, user_id, community.id)
    if membership is None or membership.status != MembershipStatus.PENDING:
        raise HTTPException(status_code=404, detail="No pending request from this user.")
    return membership


def approve_membership(session: Session, membership: Membership) -> Membership:
    """Approve a pending join request."""
    membership.status = MembershipStatus.APPROVED
    session.add(membership)
    session.commit()
    session.refresh(membership)
    return membership


def reject_membership(session: Session, membership: Membership) -> None:
    """Reject a pending join request by deleting it. The student may ask again later."""
    session.delete(membership)
    session.commit()


def request_official_status(
    session: Session, user: User, community: Community, reason: str
) -> OfficialRequest:
    """Record an organizer's request for official status. Only one may wait at a time."""
    if community.is_official:
        raise HTTPException(status_code=409, detail="This community is already official.")
    waiting = select(OfficialRequest).where(
        OfficialRequest.community_id == community.id,
        OfficialRequest.status == RequestStatus.PENDING,
    )
    if session.exec(waiting).first() is not None:
        raise HTTPException(
            status_code=409,
            detail="A request for this community is already waiting for a decision.",
        )

    request = OfficialRequest(
        community_id=community.id, requester_id=user.id, reason=reason.strip()
    )
    session.add(request)
    session.commit()
    session.refresh(request)
    return request


def list_pending_official_requests(session: Session) -> list[OfficialRequest]:
    """Return the official status requests that still wait for an admin."""
    query = select(OfficialRequest).where(OfficialRequest.status == RequestStatus.PENDING)
    return list(session.exec(query.order_by(OfficialRequest.id)).all())


def get_official_request_or_404(session: Session, request_id: int) -> OfficialRequest:
    """Return the official status request, or answer 404."""
    request = session.get(OfficialRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Official request not found.")
    return request


def decide_official_request(
    session: Session, admin: User, request: OfficialRequest, decision: str
) -> OfficialRequest:
    """Approve or reject a request. Approving gives the community official status."""
    if request.status != RequestStatus.PENDING:
        raise HTTPException(status_code=409, detail="This request has already been decided.")

    request.status = RequestStatus(decision)
    request.reviewer_id = admin.id
    request.decided_at = utc_now()
    if request.status == RequestStatus.APPROVED:
        community = session.get(Community, request.community_id)
        community.is_official = True
        session.add(community)
    session.add(request)
    session.commit()
    session.refresh(request)
    return request
