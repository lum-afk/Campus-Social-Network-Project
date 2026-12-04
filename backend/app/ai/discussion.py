"""Select only published discussion text visible to the requesting user."""

from fastapi import HTTPException
from sqlmodel import Session

from app.auth.models import User
from app.posts.service import get_visible_post, list_comments, visible_text

MAX_DISCUSSION_BYTES = 5000


def discussion_text(session: Session, user: User, post_id: int) -> str:
    post = get_visible_post(session, user, post_id)
    parts = [f"Post: {visible_text(post.body)}"]
    parts.extend(f"Comment: {comment.body}" for comment in list_comments(session, user, post_id))
    text = "\n".join(parts)
    if len(text.encode("utf-8")) > MAX_DISCUSSION_BYTES:
        raise HTTPException(422, "Discussion is too long to summarize in one request.")
    return text
