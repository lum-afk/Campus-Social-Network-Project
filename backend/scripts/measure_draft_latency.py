"""Measure NFR-10: 95% of saved draft updates reach the other collaborators within 2 seconds,
with 10 active collaborators.

Run from the backend folder:  uv run python -m scripts.measure_draft_latency
It uses its own temporary database, so sila.db is never touched.

How it works: 10 organizers connect to the same draft through the real server (uvicorn).
They take turns saving, 50 saves in total. After each save we read the update from every
connection and note how long it took. We read the connections one after another, so each
time we record is the real delivery time OR LATER: the result is an upper bound.
"""

import json
import os
import socket
import tempfile
import threading
import time
from contextlib import ExitStack
from pathlib import Path

# Point the app at a temporary database BEFORE importing it (settings are read at import).
DATABASE = Path(tempfile.mkdtemp()) / "latency.db"
os.environ["DATABASE_URL"] = f"sqlite:///{DATABASE}"

import uvicorn
from sqlmodel import Session
from websockets.sync.client import connect

from app.auth.models import User
from app.communities.models import Community, CommunityRole, Membership, MembershipStatus
from app.core.database import create_tables, engine
from app.core.security import create_access_token
from app.drafts.models import Draft
from app.main import app

COLLABORATORS = 10
SAVES = 50
TARGET_SECONDS = 2.0


def create_draft_with_organizers() -> tuple[int, list[str]]:
    """Create one draft and COLLABORATORS organizers; return the draft id and their tokens."""
    create_tables()
    with Session(engine) as session:
        users = [
            User(
                email=f"organizer{n}@university.example",
                display_name=f"Organizer {n}",
                password_hash="not-used",
                is_verified=True,
            )
            for n in range(COLLABORATORS)
        ]
        session.add_all(users)
        session.flush()
        community = Community(name="Latency Club", creator_id=users[0].id)
        session.add(community)
        session.flush()
        for user in users:
            session.add(
                Membership(
                    user_id=user.id,
                    community_id=community.id,
                    role=CommunityRole.ORGANIZER,
                    status=MembershipStatus.APPROVED,
                )
            )
        draft = Draft(community_id=community.id, owner_id=users[0].id, title="Latency test")
        session.add(draft)
        session.commit()
        return draft.id, [create_access_token(user.id) for user in users]


def start_server() -> tuple[uvicorn.Server, int]:
    """Start the real server on a free port in a background thread."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    return server, port


def percentile_95(values: list[float]) -> float:
    """The value that 95% of the measurements are at or below."""
    ordered = sorted(values)
    return ordered[max(0, int(len(ordered) * 0.95) - 1)]


def main() -> None:
    """Run the measurement and print the result against the NFR-10 target."""
    draft_id, tokens = create_draft_with_organizers()
    server, port = start_server()
    url = f"ws://127.0.0.1:{port}/api/v1/drafts/{draft_id}/events?token="
    delays = []

    # ExitStack opens all 10 connections with `with` and closes every one of them at the end.
    with ExitStack() as stack:
        clients = [stack.enter_context(connect(url + token)) for token in tokens]
        for client in clients:
            json.loads(client.recv())  # the draft.state each client gets on joining

        for version in range(1, SAVES + 1):
            sender = clients[version % COLLABORATORS]  # collaborators take turns saving
            started = time.perf_counter()
            save = {"type": "draft.save", "version": version, "body": f"<p>Update {version}</p>"}
            sender.send(json.dumps(save))
            for client in clients:
                message = json.loads(client.recv(timeout=10))
                assert message["type"] == "draft.saved" and message["version"] == version + 1
                delays.append(time.perf_counter() - started)

    server.should_exit = True

    p95 = percentile_95(delays)
    print(f"Collaborators: {COLLABORATORS}, saves: {SAVES}, deliveries measured: {len(delays)}")
    print(
        f"95% of updates arrived within {p95 * 1000:.1f} ms (slowest: {max(delays) * 1000:.1f} ms)"
    )
    verdict = "PASS" if p95 <= TARGET_SECONDS else "FAIL"
    print(f"NFR-10 target: 95% within {TARGET_SECONDS:.0f} s -> {verdict}")


if __name__ == "__main__":
    main()
