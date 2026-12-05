"""Rules for shared drafts (FR-04): who may edit them, saving with a version check, publishing.

Only approved organizers of a draft's community may see or change it.
"""

from fastapi import HTTPException
from sqlmodel import Session, select, update

from app.auth.models import User, utc_now
from app.communities.models import Community, CommunityRole, Membership, MembershipStatus
from app.communities.service import is_organizer
from app.core.sanitize import clean_html
from app.drafts.models import Draft, DraftStatus
from app.drafts.schemas import DraftCreate, DraftPublish
from app.posts.schemas import PostCreate
from app.posts.service import create_post, visible_text

MAX_VISIBLE_CHARACTERS = 2000


def organized_communities(session: Session, user: User) -> list[Community]:
    """Return the communities where the user is an approved organizer."""
    query = (
        select(Community)
        .join(Membership, Membership.community_id == Community.id)
        .where(
            Membership.user_id == user.id,
            Membership.role == CommunityRole.ORGANIZER,
            Membership.status == MembershipStatus.APPROVED,
        )
        .order_by(Community.name)
    )
    return list(session.exec(query).all())


def get_draft_for_organizer(session: Session, user_id: int, draft_id: int) -> Draft:
    """Return the draft, or answer 404 if it is missing or the user may not see it.

    Both cases get the same answer, so outsiders cannot learn which drafts exist.
    """
    draft = session.get(Draft, draft_id)
    if draft is None or not is_organizer(session, user_id, draft.community_id):
        raise HTTPException(status_code=404, detail="Draft not found.")
    return draft


def create_draft(session: Session, user: User, data: DraftCreate) -> Draft:
    """Start an empty draft in a community the user organizes."""
    if session.get(Community, data.community_id) is None:
        raise HTTPException(status_code=404, detail="Community not found.")
    if not is_organizer(session, user.id, data.community_id):
        raise HTTPException(
            status_code=403, detail="Only organizers of this community can start drafts."
        )
    draft = Draft(community_id=data.community_id, owner_id=user.id, title=data.title)
    session.add(draft)
    session.commit()
    session.refresh(draft)
    return draft


def list_drafts(session: Session, user: User) -> list[Draft]:
    """Return the drafts of every community the user organizes, newest change first."""
    community_ids = [community.id for community in organized_communities(session, user)]
    query = (
        select(Draft).where(Draft.community_id.in_(community_ids)).order_by(Draft.updated_at.desc())
    )
    return list(session.exec(query).all())


def clean_draft_body(body: str) -> str:
    """Clean the rich text with the shared allow-list and check its length.

    An empty draft may be saved (it cannot be published). Raises ValueError when the
    visible text is longer than 2,000 characters.
    """
    cleaned = clean_html(body)
    if len(visible_text(cleaned)) > MAX_VISIBLE_CHARACTERS:
        raise ValueError("A draft can have at most 2000 visible characters.")
    return cleaned


def save_draft(session: Session, draft_id: int, version: int, body: str) -> tuple[bool, Draft]:
    """Save new text only if the draft is still at the version the user started from.

    The check and the save are ONE database statement: "update the draft WHERE its
    version is still N". So when two organizers save at the same moment, exactly one
    update matches and wins; the other changes nothing. Returns (saved, latest draft).
    """
    statement = (
        update(Draft)
        .where(
            Draft.id == draft_id,
            Draft.version == version,
            Draft.status == DraftStatus.EDITING,
        )
        .values(body=body, version=Draft.version + 1, updated_at=utc_now())
    )
    result = session.exec(statement)
    session.commit()
    saved = result.rowcount == 1

    latest = session.get(Draft, draft_id)
    session.refresh(latest)  # read what is in the database now, not a cached copy
    return saved, latest


def publish_draft(
    session: Session, user: User, draft_id: int, data: DraftPublish
) -> tuple[Draft, bool]:
    """Turn a draft into a post. Returns (draft, created).

    Publishing twice returns the same post (created is False the second time).
    The post is created and the draft is marked published together: if either
    step fails, neither is saved.
    """
    draft = get_draft_for_organizer(session, user.id, draft_id)
    if draft.status == DraftStatus.PUBLISHED:
        return draft, False
    if data.version != draft.version:
        raise HTTPException(
            status_code=409,
            detail="The draft changed since you reviewed it. Review the latest version.",
        )

    # create_post checks the text (1-2000 visible characters), the membership and the
    # audience rules. commit=False: keep the post unsaved until the draft is updated too.
    post_data = PostCreate(body=draft.body, audience=data.audience, community_id=draft.community_id)
    post = create_post(session, user, post_data, commit=False)

    # Same idea as save_draft: only mark it published if nobody saved or published meanwhile.
    statement = (
        update(Draft)
        .where(
            Draft.id == draft_id,
            Draft.version == data.version,
            Draft.status == DraftStatus.EDITING,
        )
        .values(status=DraftStatus.PUBLISHED, published_post_id=post.id, updated_at=utc_now())
    )
    if session.exec(statement).rowcount != 1:
        session.rollback()  # throws away the unsaved post too
        latest = get_draft_for_organizer(session, user.id, draft_id)
        if latest.status == DraftStatus.PUBLISHED:
            return latest, False
        raise HTTPException(
            status_code=409,
            detail="The draft changed since you reviewed it. Review the latest version.",
        )
    session.commit()
    session.refresh(draft)
    return draft, True
