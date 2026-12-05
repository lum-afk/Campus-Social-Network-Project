"""Regression test: the real server (uvicorn) can serve WebSockets.

The other WebSocket tests use FastAPI's TestClient, which does not go through uvicorn.
They kept passing while uvicorn could not serve WebSockets at all, because the
`websockets` library was missing. This test starts the real server and connects to it
the way a browser does, so that mistake cannot come back.
"""

import json
import socket
import threading
import time

import uvicorn
from websockets.sync.client import connect

from app.core.database import get_session
from app.main import app


def free_port() -> int:
    """Ask the operating system for a port nobody is using."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def test_fr04_real_server_accepts_websocket_connections(session):
    app.dependency_overrides[get_session] = lambda: session
    port = free_port()
    # lifespan="off": skip the startup step, which would create tables in the real sila.db.
    # The test database is supplied through the dependency override above instead.
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="error", lifespan="off"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        while not server.started:  # wait until the server is listening
            time.sleep(0.05)

        with connect(f"ws://127.0.0.1:{port}/api/v1/drafts/1/events") as websocket:
            message = json.loads(websocket.recv())

        # No token: the server answers with our error, so the connection really opened.
        assert message["code"] == "unauthorized"
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        app.dependency_overrides.clear()
