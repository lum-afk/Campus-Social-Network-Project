"""Tests for the draft room manager (FR-04, real-time collaboration).

They use a fake WebSocket that records what it is sent (a test double, lecture 10),
so no server or login is needed. The full WebSocket test comes with the endpoint.
"""

import asyncio

from app.drafts.rooms import POLICY_VIOLATION, DraftRooms

UPDATE = {"type": "draft.saved", "draft_id": 42, "body": "<p>Hi</p>", "version": 8}


class FakeWebSocket:
    """Stands in for a real connection: remembers sent messages and how it was closed."""

    def __init__(self, broken: bool = False) -> None:
        self.sent: list[dict] = []
        self.close_code: int | None = None
        self.broken = broken  # True = behaves like a connection that already dropped

    async def send_json(self, message: dict) -> None:
        if self.broken:
            raise RuntimeError("connection closed")
        self.sent.append(message)

    async def close(self, code: int = 1000) -> None:
        self.close_code = code


def everyone_allowed(_user_id: int) -> bool:
    return True


def test_fr04_update_reaches_everyone_in_the_room():
    rooms = DraftRooms()
    alice, bilal = FakeWebSocket(), FakeWebSocket()
    rooms.join(42, alice, user_id=1)
    rooms.join(42, bilal, user_id=2)

    asyncio.run(rooms.broadcast(42, UPDATE, everyone_allowed))

    assert alice.sent == [UPDATE]
    assert bilal.sent == [UPDATE]


def test_fr04_update_does_not_reach_another_draft():
    rooms = DraftRooms()
    alice, chen = FakeWebSocket(), FakeWebSocket()
    rooms.join(42, alice, user_id=1)
    rooms.join(15, chen, user_id=3)

    asyncio.run(rooms.broadcast(42, UPDATE, everyone_allowed))

    assert alice.sent == [UPDATE]
    assert chen.sent == []


def test_fr04_after_leaving_no_more_updates():
    rooms = DraftRooms()
    alice, bilal = FakeWebSocket(), FakeWebSocket()
    rooms.join(42, alice, user_id=1)
    rooms.join(42, bilal, user_id=2)

    rooms.leave(42, bilal)
    asyncio.run(rooms.broadcast(42, UPDATE, everyone_allowed))

    assert alice.sent == [UPDATE]
    assert bilal.sent == []


def test_fr04_dropped_connection_is_removed_and_others_still_receive():
    rooms = DraftRooms()
    dropped, bilal = FakeWebSocket(broken=True), FakeWebSocket()
    rooms.join(42, dropped, user_id=1)
    rooms.join(42, bilal, user_id=2)

    asyncio.run(rooms.broadcast(42, UPDATE, everyone_allowed))

    assert bilal.sent == [UPDATE]
    assert rooms.rooms[42] == [(bilal, 2)]


def test_fr04_user_who_lost_access_is_disconnected_and_gets_no_update():
    rooms = DraftRooms()
    alice, removed = FakeWebSocket(), FakeWebSocket()
    rooms.join(42, alice, user_id=1)
    rooms.join(42, removed, user_id=2)

    def only_alice(user_id: int) -> bool:
        return user_id == 1

    asyncio.run(rooms.broadcast(42, UPDATE, only_alice))

    assert alice.sent == [UPDATE]
    assert removed.sent == [
        {
            "type": "draft.error",
            "code": "forbidden",
            "detail": "You no longer have access to this draft.",
        }
    ]
    assert removed.close_code == POLICY_VIOLATION
    assert rooms.rooms[42] == [(alice, 1)]
