"""REST API endpoints for content moderation."""

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.auth.models import User
from app.core.database import get_session
from app.core.deps import get_current_user
from app.moderation import service
from app.moderation.models import ReportStatus
from app.moderation.schemas import (
    AppealCreate,
    AppealRead,
    AppealResolutionRead,
    AppealReviewCreate,
    DecisionCreate,
    DecisionRead,
    ReportCreate,
    ReportRead,
)

router = APIRouter(prefix="/moderation", tags=["moderation"])


@router.post(
    "/reports",
    status_code=201,
    response_model=ReportRead,
    summary="Report inappropriate content",
    responses={
        401: {"description": "Authentication required"},
        403: {"description": "Verified account required"},
        404: {"description": "Content not found"},
        422: {"description": "Invalid report data"},
    },
)
def create_report(
    data: ReportCreate,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    """Submit a report about a visible post or comment."""
    return service.create_report(session, user, data)


@router.get(
    "/reports",
    response_model=list[ReportRead],
    summary="List moderation reports",
    responses={
        401: {"description": "Authentication required"},
        403: {"description": "Moderator access required"},
    },
)
def list_reports(
    status: ReportStatus | None = None,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    """List reports, optionally filtered by status."""
    return service.list_reports(session, user, status)


@router.post(
    "/reports/{report_id}/decision",
    response_model=DecisionRead,
    summary="Resolve or dismiss a report",
    responses={
        401: {"description": "Authentication required"},
        403: {"description": "Moderator access required"},
        404: {"description": "Report or content not found"},
        409: {"description": "Report or content state conflict"},
        422: {"description": "Invalid decision data"},
    },
)
def decide_report(
    report_id: int,
    data: DecisionCreate,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    """Record a moderator decision and update content visibility."""
    return service.decide_report(session, user, report_id, data)


@router.post("/appeals", status_code=201, response_model=AppealRead)
def create_appeal(
    data: AppealCreate,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    return service.create_appeal(session, user, data)


@router.get("/appeals", response_model=list[AppealRead])
def list_appeals(session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    return service.list_appeals(session, user)


@router.get("/decisions/mine", response_model=list[DecisionRead])
def list_my_decisions(
    session: Session = Depends(get_session), user: User = Depends(get_current_user)
):
    return service.list_my_decisions(session, user)


@router.patch("/appeals/{appeal_id}", response_model=AppealResolutionRead)
def review_appeal(
    appeal_id: int,
    data: AppealReviewCreate,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    return service.review_appeal(session, user, appeal_id, data)
