"""Business rules for content moderation."""

from datetime import UTC, timedelta

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.auth.models import GlobalRole, User, utc_now
from app.moderation.models import (
    Appeal,
    AppealResolution,
    AppealStatus,
    ModerationAction,
    ModerationDecision,
    Report,
    ReportStatus,
)
from app.moderation.schemas import AppealCreate, AppealReviewCreate, DecisionCreate, ReportCreate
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


def decision_content(session: Session, decision: ModerationDecision):
    report = session.get(Report, decision.report_id)
    if report is None:
        raise HTTPException(404, "Report not found.")
    content = (
        session.get(Comment, report.comment_id)
        if report.comment_id is not None
        else session.get(Post, report.post_id)
    )
    if content is None:
        raise HTTPException(404, "Content not found.")
    return report, content


def create_appeal(session: Session, user: User, data: AppealCreate) -> Appeal:
    decision = session.get(ModerationDecision, data.decision_id)
    if decision is None:
        raise HTTPException(404, "Decision not found.")
    _, content = decision_content(session, decision)
    if not user.is_verified or content.author_id != user.id:
        raise HTTPException(403, "Only the affected author may appeal.")
    if decision.action != ModerationAction.HIDE:
        raise HTTPException(409, "Only hiding decisions may be appealed.")
    decided_at = decision.created_at
    if decided_at.tzinfo is None:
        decided_at = decided_at.replace(tzinfo=UTC)
    if utc_now() > decided_at + timedelta(days=7):
        raise HTTPException(422, "The seven-day appeal deadline has passed.")
    independent = session.exec(
        select(User).where(
            User.global_role == GlobalRole.MODERATOR,
            User.is_verified == True,
            User.id != decision.moderator_id,
            User.id != user.id,
        )
    ).first()
    appeal = Appeal(
        decision_id=decision.id,
        appellant_id=user.id,
        reason=data.reason,
        status=AppealStatus.PENDING if independent else AppealStatus.ESCALATED,
    )
    session.add(appeal)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(409, "This decision already has an appeal.") from exc
    session.refresh(appeal)
    return appeal


def list_appeals(session: Session, user: User) -> list[Appeal]:
    statement = select(Appeal)
    if user.is_verified and user.global_role == GlobalRole.ADMIN:
        statement = statement.where(
            (Appeal.status == AppealStatus.ESCALATED) | (Appeal.appellant_id == user.id)
        )
    elif not user.is_verified or user.global_role != GlobalRole.MODERATOR:
        statement = statement.where(Appeal.appellant_id == user.id)
    return list(session.exec(statement.order_by(Appeal.created_at.desc())).all())


def list_my_decisions(session: Session, user: User) -> list[ModerationDecision]:
    decisions = session.exec(
        select(ModerationDecision).where(ModerationDecision.action == ModerationAction.HIDE)
    ).all()
    return [
        decision
        for decision in decisions
        if decision_content(session, decision)[1].author_id == user.id
    ]


def review_appeal(
    session: Session, user: User, appeal_id: int, data: AppealReviewCreate
) -> AppealResolution:
    if not user.is_verified or user.global_role not in (GlobalRole.MODERATOR, GlobalRole.ADMIN):
        raise HTTPException(403, "Reviewer access required.")
    appeal = session.get(Appeal, appeal_id)
    if appeal is None:
        raise HTTPException(404, "Appeal not found.")
    decision = session.get(ModerationDecision, appeal.decision_id)
    if user.id in (decision.moderator_id, appeal.appellant_id):
        raise HTTPException(403, "An independent reviewer is required.")
    if appeal.status not in (AppealStatus.PENDING, AppealStatus.ESCALATED):
        raise HTTPException(409, "Appeal already resolved.")
    required_role = (
        GlobalRole.ADMIN if appeal.status == AppealStatus.ESCALATED else GlobalRole.MODERATOR
    )
    if user.global_role != required_role:
        raise HTTPException(403, "Incorrect reviewer role for this appeal stage.")
    if appeal.status == AppealStatus.ESCALATED and data.outcome == AppealStatus.ESCALATED:
        raise HTTPException(409, "Appeal already escalated.")
    if data.outcome == AppealStatus.OVERTURNED:
        report, content = decision_content(session, decision)
        target = (
            Report.comment_id == report.comment_id
            if report.comment_id is not None
            else Report.post_id == report.post_id
        )
        other_decisions = session.exec(
            select(ModerationDecision)
            .join(Report)
            .where(
                target,
                ModerationDecision.id != decision.id,
                ModerationDecision.action == ModerationAction.HIDE,
            )
        ).all()
        active = any(
            session.exec(
                select(Appeal).where(
                    Appeal.decision_id == other.id, Appeal.status == AppealStatus.OVERTURNED
                )
            ).first()
            is None
            for other in other_decisions
        )
        if not active and content.status == ContentStatus.HIDDEN:
            content.status = ContentStatus.PUBLISHED
            session.add(content)
    appeal.status = data.outcome
    resolution = AppealResolution(
        appeal_id=appeal.id, reviewer_id=user.id, outcome=data.outcome, reason=data.reason
    )
    session.add(appeal)
    session.add(resolution)
    session.commit()
    session.refresh(resolution)
    return resolution
