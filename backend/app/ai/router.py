"""Authenticated, on-demand discussion summarization (FR-08)."""

from fastapi import APIRouter, Depends, Path
from sqlmodel import Session

from app.ai.discussion import discussion_text
from app.ai.provider import generate_summary
from app.ai.schemas import SummaryRead
from app.auth.models import User
from app.core.database import get_session
from app.core.deps import get_current_user

router = APIRouter(tags=["AI Summarization"])


@router.post(
    "/posts/{post_id}/summary",
    response_model=SummaryRead,
    summary="Summarize a visible discussion",
    responses={
        401: {"description": "Not logged in"},
        404: {"description": "Post not found or not visible"},
        422: {"description": "Invalid input or discussion too long"},
        502: {"description": "Invalid or failed provider response"},
        503: {"description": "AI unavailable"},
        504: {"description": "AI provider timed out"},
    },
)
def summarize_discussion(
    post_id: int = Path(gt=0),
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
) -> SummaryRead:
    """Generate a summary without modifying the original discussion."""
    text = discussion_text(session, user, post_id)
    summary = generate_summary(text)
    return SummaryRead(post_id=post_id, summary=summary)
