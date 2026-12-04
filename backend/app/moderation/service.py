"""Business rules for content moderation."""

from fastapi import HTTPException
from sqlmodel import Session, select

from app.auth.models import GlobalRole, User
from app.moderation.models import Report, ReportStatus
from app.moderation.schemas import ReportCreate
from app.posts.models import Comment, ContentStatus, Post
from app.posts.service import can_view_post


def require_moderator(user: User) -> None:
    """Allow only verified moderators to manage reports."""
    if not user.is_verified or user.global_role != GlobalRole.MODERATOR:
        raise HTTPException(
            status_code=403,
            detail="Moderator access required.",
        )


def create_report(
    session: Session,
    user: User,
    data: ReportCreate,
) -> Report:
    """Allow verified users to report visible content."""
    if not user.is_verified:
        raise HTTPException(
            status_code=403,
            detail="Verified account required.",
        )

    if data.comment_id is not None:
        comment = session.get(Comment, data.comment_id)

        if comment is None or comment.status != ContentStatus.PUBLISHED:
            raise HTTPException(
                status_code=404,
                detail="Content not found.",
            )

        post = session.get(Post, comment.post_id)
    else:
        post = session.get(Post, data.post_id)

    if post is None or not can_view_post(session, user, post):
        raise HTTPException(
            status_code=404,
            detail="Content not found.",
        )

    report = Report(
        reporter_id=user.id,
        post_id=data.post_id,
        comment_id=data.comment_id,
        reason=data.reason,
    )

    session.add(report)
    session.commit()
    session.refresh(report)

    return report


def list_reports(
    session: Session,
    user: User,
    status: ReportStatus | None = None,
) -> list[Report]:
    """Return reports to authorized moderators."""
    require_moderator(user)

    statement = select(Report)

    if status is not None:
        statement = statement.where(Report.status == status)

    statement = statement.order_by(Report.created_at.desc())

    return list(session.exec(statement).all())
