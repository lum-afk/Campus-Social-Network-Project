"""Business rules for posts and audience control (FR-03 and FR-05)."""

from html.parser import HTMLParser

from fastapi import HTTPException
from sqlmodel import Session

from app.auth.models import User
from app.communities.models import Community, Visibility
from app.communities.service import is_approved_member
from app.core.sanitize import clean_html
from app.posts.models import Audience, ContentStatus, Post
from app.posts.schemas import PostCreate


class VisibleTextParser(HTMLParser):
    """Extract text from HTML without counting its tags."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data: str) -> None:
        """Collect the text inside HTML elements."""
        self.parts.append(data)


def visible_text(body: str) -> str:
    """Return the visible text of cleaned HTML."""
    parser = VisibleTextParser()
    parser.feed(body)
    parser.close()
    return "".join(parser.parts).strip()


def validate_post_body(body: str) -> str:
    """Clean HTML and enforce the 2000-character limit."""
    cleaned = clean_html(body)
    text = visible_text(cleaned)

    if not 1 <= len(text) <= 2000:
        raise HTTPException(
            status_code=422,
            detail="Post must contain between 1 and 2000 visible characters.",
        )

    return cleaned


def can_view_post(session: Session, user: User, post: Post) -> bool:
    """Return True only if the user may view the published post."""
    if not user.is_verified:
        return False

    if post.status != ContentStatus.PUBLISHED:
        return False

    if post.community_id is not None:
        community = session.get(Community, post.community_id)

        if community is None:
            return False

        if community.visibility == Visibility.RESTRICTED or post.audience == Audience.COMMUNITY:
            return is_approved_member(session, user.id, community.id)

    elif post.audience == Audience.COMMUNITY:
        return False

    return post.audience == Audience.UNIVERSITY


def get_visible_post(session: Session, user: User, post_id: int) -> Post:
    """Return a visible post, or answer 404 if it is unavailable."""
    post = session.get(Post, post_id)

    if post is None or not can_view_post(session, user, post):
        raise HTTPException(
            status_code=404,
            detail="Post not found.",
        )

    return post


def create_post(
    session: Session,
    user: User,
    data: PostCreate,
    *,
    commit: bool = True,
) -> Post:
    """Validate, sanitize and create a post for a verified user."""
    if not user.is_verified:
        raise HTTPException(
            status_code=403,
            detail="Only verified users can publish posts.",
        )

    body = validate_post_body(data.body)

    if data.audience == Audience.COMMUNITY and data.community_id is None:
        raise HTTPException(
            status_code=422,
            detail="A community must be selected.",
        )

    if data.community_id is not None:
        community = session.get(Community, data.community_id)

        if community is None:
            raise HTTPException(
                status_code=404,
                detail="Community not found.",
            )

        if not is_approved_member(session, user.id, community.id):
            raise HTTPException(
                status_code=403,
                detail="Only approved members can publish in this community.",
            )

        if community.visibility == Visibility.RESTRICTED and data.audience != Audience.COMMUNITY:
            raise HTTPException(
                status_code=422,
                detail="Restricted community posts must remain community-only.",
            )

    post = Post(
        author_id=user.id,
        community_id=data.community_id,
        body=body,
        audience=data.audience,
    )

    session.add(post)

    if commit:
        session.commit()
        session.refresh(post)
    else:
        session.flush()

    return post
