"""Business rules for posts and audience control (FR-03 and FR-05)."""

from html.parser import HTMLParser

from fastapi import HTTPException
from sqlalchemy.dialects.sqlite import insert
from sqlmodel import Session, select

from app.auth.models import User
from app.communities.models import Community, Visibility
from app.communities.service import is_approved_member
from app.core.sanitize import clean_html
from app.posts.models import Audience, Comment, ContentStatus, Like, Post
from app.posts.schemas import CommentCreate, PostCreate, PostUpdate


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


def list_posts(session: Session, user: User) -> list[Post]:
    """Return only posts the user is allowed to view."""
    posts = session.exec(select(Post).order_by(Post.id.desc())).all()

    return [post for post in posts if can_view_post(session, user, post)]


def update_post(
    session: Session,
    user: User,
    post_id: int,
    data: PostUpdate,
) -> Post:
    """Allow an author to update their own visible post."""
    post = get_visible_post(session, user, post_id)

    if post.author_id != user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the author can edit this post.",
        )

    body = validate_post_body(data.body)

    if data.audience == Audience.COMMUNITY and data.community_id is None:
        raise HTTPException(
            status_code=422,
            detail="A community must be selected.",
        )

    if data.community_id != post.community_id:
        raise HTTPException(
            status_code=422,
            detail="A post cannot be moved to another community.",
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
                detail="Only approved members can edit community posts.",
            )

        if community.visibility == Visibility.RESTRICTED and data.audience != Audience.COMMUNITY:
            raise HTTPException(
                status_code=422,
                detail="Restricted community posts must remain community-only.",
            )

    post.body = body
    post.audience = data.audience

    session.add(post)
    session.commit()
    session.refresh(post)

    return post


def delete_post(
    session: Session,
    user: User,
    post_id: int,
) -> None:
    """Allow the author to mark their own post as deleted."""
    post = get_visible_post(session, user, post_id)

    if post.author_id != user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the author can delete this post.",
        )

    post.status = ContentStatus.DELETED

    session.add(post)
    session.commit()


def like_post(
    session: Session,
    user: User,
    post_id: int,
) -> None:
    """Like a visible post without creating duplicate likes."""
    post = get_visible_post(session, user, post_id)

    statement = insert(Like).values(
        user_id=user.id,
        post_id=post.id,
    )

    statement = statement.on_conflict_do_nothing(index_elements=["user_id", "post_id"])

    session.exec(statement)
    session.commit()


def unlike_post(
    session: Session,
    user: User,
    post_id: int,
) -> None:
    """Remove the user's like from a visible post."""
    post = get_visible_post(session, user, post_id)

    existing = session.get(Like, (user.id, post.id))

    if existing is not None:
        session.delete(existing)
        session.commit()


def create_comment(
    session: Session,
    user: User,
    post_id: int,
    data: CommentCreate,
) -> Comment:
    """Create a plain-text comment on a visible post."""
    post = get_visible_post(session, user, post_id)

    body = data.body.strip()

    if not 1 <= len(body) <= 500:
        raise HTTPException(
            status_code=422,
            detail="Comment must contain between 1 and 500 characters.",
        )

    comment = Comment(
        post_id=post.id,
        author_id=user.id,
        body=body,
    )

    session.add(comment)
    session.commit()
    session.refresh(comment)

    return comment


def list_comments(
    session: Session,
    user: User,
    post_id: int,
) -> list[Comment]:
    """Return published comments from a visible post."""
    post = get_visible_post(session, user, post_id)

    query = (
        select(Comment)
        .where(
            Comment.post_id == post.id,
            Comment.status == ContentStatus.PUBLISHED,
        )
        .order_by(Comment.id)
    )

    return list(session.exec(query).all())
