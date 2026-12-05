"""WebSocket channel for editing a draft together (FR-04). Contract: docs/websocket.md.

Flow: check who connects -> join the draft's room -> send the latest version ->
then, for every draft.save: check the message, check access again, clean the text,
save with the version check, and broadcast the result.

The rooms live in memory, so Sila runs as one backend process (see rooms.py).
The database calls are short and synchronous; at our scale that is fine.
"""

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session

from app.auth.models import User
from app.communities.service import is_organizer
from app.core.database import get_session
from app.core.security import decode_access_token
from app.drafts.models import Draft, DraftStatus
from app.drafts.rooms import POLICY_VIOLATION, rooms
from app.drafts.schemas import DraftSaveMessage
from app.drafts.service import clean_draft_body, save_draft

router = APIRouter()


def draft_message(message_type: str, draft: Draft) -> dict:
    """Build a draft.state, draft.saved or draft.conflict message from a draft."""
    message = {
        "type": message_type,
        "draft_id": draft.id,
        "body": draft.body,
        "version": draft.version,
    }
    if message_type == "draft.conflict":
        message["detail"] = "Someone saved a newer version. Review it and save again."
    return message


def error_message(code: str, detail: str) -> dict:
    """Build a draft.error message."""
    return {"type": "draft.error", "code": code, "detail": detail}


async def refuse(websocket: WebSocket, code: str, detail: str) -> None:
    """Tell a client why it may not join, then close with 1008 (policy violation)."""
    await websocket.send_json(error_message(code, detail))
    await websocket.close(code=POLICY_VIOLATION)


@router.websocket("/drafts/{draft_id}/events")
async def draft_events(
    websocket: WebSocket,
    draft_id: int,
    token: str | None = None,
    session: Session = Depends(get_session),
) -> None:
    """Edit a draft live with the other organizers of its community.

    The login token travels as ?token=..., because a browser cannot send an
    Authorization header when it opens a WebSocket.
    Required role: approved organizer of the draft's community.
    """
    await websocket.accept()

    # 1. Who is connecting? Same rule as get_current_user: a valid token of a verified user.
    user_id = decode_access_token(token) if token else None
    user = session.get(User, user_id) if user_id is not None else None
    if user is None or not user.is_verified:
        await refuse(websocket, "unauthorized", "Login token is missing, invalid or expired.")
        return

    # 2. May they open this draft? A missing draft gets the same answer, so outsiders
    #    cannot learn which drafts exist.
    draft = session.get(Draft, draft_id)
    if draft is None or not is_organizer(session, user.id, draft.community_id):
        await refuse(websocket, "forbidden", "You may not open this draft.")
        return
    community_id = draft.community_id

    def still_organizer(member_id: int) -> bool:
        """Ask the database again: is this user still an organizer of the draft's community?"""
        return is_organizer(session, member_id, community_id)

    # 3. Join the room and send the latest version. A reconnect is just a new join,
    #    so a returning page always continues from the newest saved version.
    rooms.join(draft_id, websocket, user.id)
    try:
        await websocket.send_json(draft_message("draft.state", draft))
        while True:
            raw = await websocket.receive_text()

            try:
                message = DraftSaveMessage.model_validate_json(raw)
            except ValidationError as error:
                first = error.errors()[0]
                await websocket.send_json(
                    error_message("invalid_message", f"Invalid message: {first['msg']}")
                )
                continue  # a bad message does not close the connection

            # This connection keeps one database session, so forget cached rows and
            # read what other connections saved (for example a removed membership).
            session.expire_all()
            if not still_organizer(user.id):
                await rooms.disconnect_without_access(draft_id, websocket)
                return

            draft = session.get(Draft, draft_id)
            if draft.status == DraftStatus.PUBLISHED:
                await websocket.send_json(
                    error_message(
                        "read_only", "This draft was published and can no longer be edited."
                    )
                )
                continue

            try:
                body = clean_draft_body(message.body)
            except ValueError as error:
                await websocket.send_json(error_message("invalid_message", str(error)))
                continue

            try:
                saved, latest = save_draft(session, draft_id, message.version, body)
            except SQLAlchemyError:
                session.rollback()
                await websocket.send_json(
                    error_message("save_failed", "The draft could not be saved. Try again.")
                )
                continue

            if saved:
                # Everyone in the room, including the sender, gets the new version.
                # Each receiver's access is checked again right before sending.
                await rooms.broadcast(
                    draft_id, draft_message("draft.saved", latest), still_organizer
                )
            else:
                # Someone saved first: only the sender is told, with the newer version.
                await websocket.send_json(draft_message("draft.conflict", latest))
    except WebSocketDisconnect:
        pass  # the tab closed or the network dropped
    finally:
        rooms.leave(draft_id, websocket)
