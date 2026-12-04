"""REST API endpoints for posts and interactions."""

from fastapi import APIRouter, Depends, Response
from sqlmodel import Session, func, select

from app.auth.models import User
from app.communities.schemas import CommunityRead
from app.communities.service import is_approved_member, list_communities
from app.core.database import get_session
from app.core.deps import get_current_user
from app.posts import service
from app.posts.models import Comment, ContentStatus, Like, Post
from app.posts.schemas import (
    CommentCreate,
    CommentRead,
    LikeRead,
    PostCreate,
    PostRead,
    PostUpdate,
)

router = APIRouter(
    prefix="/posts",
    tags=["Posts and Interactions"],
    responses={
        401: {"description": "Not logged in"},
        403: {"description": "Permission denied"},
        404: {"description": "Resource not found or not visible"},
        422: {"description": "Invalid input"},
    },
)


def count_likes(session: Session, post_id: int) -> int:
    """Count the active likes belonging to a post."""
    query = select(func.count()).select_from(Like).where(Like.post_id == post_id)
    return session.exec(query).one()


def post_response(session: Session, user: User, post: Post) -> PostRead:
    """Convert a database post into its public API response."""
    author = session.get(User, post.author_id)

    comment_query = (
        select(func.count())
        .select_from(Comment)
        .where(
            Comment.post_id == post.id,
            Comment.status == ContentStatus.PUBLISHED,
        )
    )

    return PostRead(
        post_id=post.id,
        author_id=post.author_id,
        author_name=author.display_name,
        community_id=post.community_id,
        body=post.body,
        audience=post.audience,
        created_at=post.created_at,
        like_count=count_likes(session, post.id),
        comment_count=session.exec(comment_query).one(),
        liked_by_me=session.get(Like, (user.id, post.id)) is not None,
    )


def comment_response(session: Session, comment: Comment) -> CommentRead:
    """Convert a database comment into its public API response."""
    author = session.get(User, comment.author_id)

    return CommentRead(
        comment_id=comment.id,
        post_id=comment.post_id,
        author_id=comment.author_id,
        author_name=author.display_name,
        body=comment.body,
        created_at=comment.created_at,
    )


@router.get(
    "",
    response_model=list[PostRead],
    summary="List visible posts",
)
def read_posts(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Return the posts visible to the authenticated user."""
    posts = service.list_posts(session, user)

    return [post_response(session, user, post) for post in posts]


@router.post(
    "",
    response_model=PostRead,
    status_code=201,
    summary="Create a post",
)
def publish_post(
    data: PostCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Validate, sanitize and publish a new post."""
    post = service.create_post(session, user, data)
    return post_response(session, user, post)


@router.get(
    "/available-communities",
    response_model=list[CommunityRead],
    summary="List communities where the student can publish",
)
def available_communities(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Return communities in which the user has approved membership."""
    communities = list_communities(session)

    return [
        community for community in communities if is_approved_member(session, user.id, community.id)
    ]


@router.get(
    "/{post_id}",
    response_model=PostRead,
    summary="Read a post",
)
def read_post(
    post_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Return a single post if the user may view it."""
    post = service.get_visible_post(session, user, post_id)
    return post_response(session, user, post)


@router.patch(
    "/{post_id}",
    response_model=PostRead,
    summary="Edit a post",
)
def edit_post(
    post_id: int,
    data: PostUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Allow an author to update their own post."""
    post = service.update_post(session, user, post_id, data)
    return post_response(session, user, post)


@router.delete(
    "/{post_id}",
    status_code=204,
    summary="Delete a post",
)
def remove_post(
    post_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Mark the author's post as deleted."""
    service.delete_post(session, user, post_id)
    return Response(status_code=204)


@router.put(
    "/{post_id}/likes/me",
    response_model=LikeRead,
    summary="Like a post",
)
def add_like(
    post_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Record one active like from the authenticated user."""
    service.like_post(session, user, post_id)

    return LikeRead(
        post_id=post_id,
        liked=True,
        like_count=count_likes(session, post_id),
    )


@router.delete(
    "/{post_id}/likes/me",
    response_model=LikeRead,
    summary="Unlike a post",
)
def remove_like(
    post_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Remove the authenticated user's like."""
    service.unlike_post(session, user, post_id)

    return LikeRead(
        post_id=post_id,
        liked=False,
        like_count=count_likes(session, post_id),
    )


@router.post(
    "/{post_id}/comments",
    response_model=CommentRead,
    status_code=201,
    summary="Create a comment",
)
def add_comment(
    post_id: int,
    data: CommentCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Create a plain-text comment on a visible post."""
    comment = service.create_comment(session, user, post_id, data)
    return comment_response(session, comment)


@router.get(
    "/{post_id}/comments",
    response_model=list[CommentRead],
    summary="List visible comments",
)
def read_comments(
    post_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Return published comments belonging to a visible post."""
    comments = service.list_comments(session, user, post_id)

    return [comment_response(session, comment) for comment in comments]
