"""Draft rooms: who is connected to which draft, and sending updates to them.

One room per draft. The rooms live in memory, so Sila runs as one backend process
(more processes would need a message broker, lecture 17). See docs/websocket.md.
"""

from collections.abc import Callable
from contextlib import suppress

from fastapi import WebSocket, WebSocketDisconnect

# Close code 1008 means "policy violation": the user is not allowed here.
POLICY_VIOLATION = 1008

# The two errors a closed connection raises when we try to send to it:
# WebSocketDisconnect = the other side left; RuntimeError = we had already closed it.
CONNECTION_CLOSED_ERRORS = (WebSocketDisconnect, RuntimeError)

FORBIDDEN_ERROR = {
    "type": "draft.error",
    "code": "forbidden",
    "detail": "You no longer have access to this draft.",
}


class DraftRooms:
    """Keeps the open connections of each draft and sends messages to them."""

    def __init__(self) -> None:
        # draft_id -> list of (connection, user_id) pairs.
        # A list of pairs, because a WebSocket object cannot be a dictionary key.
        self.rooms: dict[int, list[tuple[WebSocket, int]]] = {}

    def join(self, draft_id: int, websocket: WebSocket, user_id: int) -> None:
        """Add a connection to the draft's room."""
        self.rooms.setdefault(draft_id, []).append((websocket, user_id))

    def leave(self, draft_id: int, websocket: WebSocket) -> None:
        """Remove a connection from the draft's room, for example when the tab closes."""
        room = self.rooms.get(draft_id, [])
        room[:] = [(ws, user_id) for ws, user_id in room if ws is not websocket]
        if not room:
            self.rooms.pop(draft_id, None)  # no one left: forget the empty room

    async def broadcast(
        self, draft_id: int, message: dict, can_receive: Callable[[int], bool]
    ) -> None:
        """Send a message to every connection in the draft's room.

        can_receive(user_id) answers "may this user still see the draft?". It is asked
        for each person right before sending, so someone who lost access while connected
        gets an error and is disconnected instead of receiving the update.
        """
        # Loop over a copy, because leave() changes the room while we loop.
        for websocket, user_id in list(self.rooms.get(draft_id, [])):
            if not can_receive(user_id):
                await self.disconnect_without_access(draft_id, websocket)
                continue
            try:
                await websocket.send_json(message)
            except CONNECTION_CLOSED_ERRORS:
                # The connection already closed (tab closed, network lost). Remove it,
                # and keep sending to everyone else.
                self.leave(draft_id, websocket)

    async def disconnect_without_access(self, draft_id: int, websocket: WebSocket) -> None:
        """Tell a user they lost access, close their connection with 1008 and remove it."""
        self.leave(draft_id, websocket)
        # If the connection was already gone, ignore it: that is the result we want anyway.
        with suppress(*CONNECTION_CLOSED_ERRORS):
            await websocket.send_json(FORBIDDEN_ERROR)
            await websocket.close(code=POLICY_VIOLATION)


# The one shared set of rooms for the whole backend.
rooms = DraftRooms()
