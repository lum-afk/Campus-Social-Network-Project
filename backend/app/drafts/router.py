"""REST endpoints for shared drafts (FR-04). Saving happens over the WebSocket in ws.py."""

from fastapi import APIRouter, Depends, Path, Response
from sqlmodel import Session

from app.auth.models import User
from app.core.database import get_session
from app.core.deps import get_current_user
from app.drafts import service
from app.drafts.schemas import (
    DraftCreate,
    DraftPublish,
    DraftPublishResult,
    DraftRead,
    OrganizedCommunity,
)

router = APIRouter(prefix="/drafts", tags=["drafts"])

NOT_LOGGED_IN = {401: {"description": "Not logged in, or the token is invalid or expired"}}
NOT_FOUND = {404: {"description": "Draft not found, or you are not an organizer of its community"}}


@router.get(
    "/communities",
    response_model=list[OrganizedCommunity],
    summary="List the communities where you can start drafts",
    responses=NOT_LOGGED_IN,
)
def list_organized_communities(
    user: User = Depends(get_current_user), session: Session = Depends(get_session)
) -> list[OrganizedCommunity]:
    """Communities where you are an approved organizer.

    Required role: any logged-in user (the list is empty if you organize none).
    """
    return [
        OrganizedCommunity(id=c.id, name=c.name)
        for c in service.organized_communities(session, user)
    ]


@router.post(
    "",
    status_code=201,
    response_model=DraftRead,
    summary="Start a new draft",
    responses={
        **NOT_LOGGED_IN,
        403: {"description": "You are not an approved organizer of this community"},
        404: {"description": "Community not found"},
        422: {"description": "Invalid input, for example an empty title"},
    },
)
def create_draft(
    data: DraftCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> DraftRead:
    """Start an empty draft (version 1) in a community you organize.

    Required role: approved organizer of the community.
    """
    return service.create_draft(session, user, data)


@router.get(
    "",
    response_model=list[DraftRead],
    summary="List your drafts",
    responses=NOT_LOGGED_IN,
)
def list_drafts(
    user: User = Depends(get_current_user), session: Session = Depends(get_session)
) -> list[DraftRead]:
    """Drafts of every community you organize, newest change first.

    Required role: any logged-in user (only drafts of communities you organize are listed).
    """
    return service.list_drafts(session, user)


@router.get(
    "/{draft_id}",
    response_model=DraftRead,
    summary="Read one draft",
    responses={**NOT_LOGGED_IN, **NOT_FOUND},
)
def read_draft(
    draft_id: int = Path(gt=0),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> DraftRead:
    """Read the latest saved version of a draft.

    Required role: approved organizer of the draft's community.
    """
    return service.get_draft_for_organizer(session, user.id, draft_id)


@router.post(
    "/{draft_id}/publish",
    status_code=201,
    response_model=DraftPublishResult,
    summary="Publish a draft as a post",
    responses={
        200: {"description": "Already published: the same post is returned again"},
        **NOT_LOGGED_IN,
        **NOT_FOUND,
        409: {"description": "The draft changed since the version you reviewed"},
        422: {"description": "The draft is empty or longer than 2,000 visible characters"},
    },
)
def publish_draft(
    data: DraftPublish,
    response: Response,
    draft_id: int = Path(gt=0),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> DraftPublishResult:
    """Create a post from the draft and make the draft read-only.

    The first publish answers 201. Publishing again answers 200 with the same post,
    so a repeated click never creates two posts.
    Required role: approved organizer of the draft's community.
    """
    draft, created = service.publish_draft(session, user, draft_id, data)
    if not created:
        response.status_code = 200
    return DraftPublishResult(
        draft_id=draft.id, post_id=draft.published_post_id, status=draft.status
    )
