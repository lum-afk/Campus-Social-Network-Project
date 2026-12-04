"""Business rules for content moderation."""

from fastapi import HTTPException
from sqlmodel import Session, select

from app.auth.models import GlobalRole, User
from app.moderation.models import (
    ModerationAction,
    ModerationDecision,
    Report,
    ReportStatus,
)
from app.moderation.schemas import DecisionCreate, ReportCreate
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


def decide_report(
    session: Session,
    user: User,
    report_id: int,
    data: DecisionCreate,
) -> ModerationDecision:
    """Resolve or dismiss a report and record the decision."""
    require_moderator(user)

    report = session.get(Report, report_id)

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Report not found.",
        )

    if report.status != ReportStatus.PENDING:
        raise HTTPException(
            status_code=409,
            detail="This report has already been processed.",
        )

    if data.action == ModerationAction.HIDE:
        if report.comment_id is not None:
            content = session.get(Comment, report.comment_id)
        else:
            content = session.get(Post, report.post_id)

        if content is None:
            raise HTTPException(
                status_code=404,
                detail="Reported content not found.",
            )

        if content.status == ContentStatus.DELETED:
            raise HTTPException(
                status_code=409,
                detail="Reported content has been deleted.",
            )

        content.status = ContentStatus.HIDDEN
        session.add(content)

        report.status = ReportStatus.RESOLVED

    else:
        report.status = ReportStatus.DISMISSED

    decision = ModerationDecision(
        report_id=report.id,
        moderator_id=user.id,
        action=data.action,
        reason=data.reason,
    )

    session.add(report)
    session.add(decision)
    session.commit()
    session.refresh(decision)

    return decision
