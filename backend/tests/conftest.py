"""Shared test setup: every test gets a fresh, empty database.

A fresh database per test means tests never depend on each other's data
(lecture 10: fixtures and isolation).
"""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.auth.models import GlobalRole, User
from app.core.database import create_tables, get_session, make_engine
from app.core.security import create_access_token, hash_password
from app.main import app


@pytest.fixture
def session(tmp_path):
    """A database session on a temporary SQLite file that pytest deletes afterwards."""
    test_engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    create_tables(test_engine)
    with Session(test_engine) as test_session:
        yield test_session
    # Close every connection the engine opened, so no database is left open.
    test_engine.dispose()


@pytest.fixture
def client(session):
    """A test client whose requests use the temporary database instead of sila.db."""
    # In tests, swap the real database session for the temporary one.
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_user(session):
    """Return a function that saves a verified, fictional user with the given global role.

    Example: organizer = make_user(role=GlobalRole.MODERATOR)
    """

    def _make_user(
        role: GlobalRole = GlobalRole.STUDENT,
        email: str | None = None,
        password: str = "CampusPass123",
        verified: bool = True,
    ) -> User:
        number = len(session.exec(select(User)).all()) + 1
        user = User(
            email=email or f"student{number}@university.example",
            display_name=f"Test Student {number}",
            password_hash=hash_password(password),
            is_verified=verified,
            global_role=role,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return user

    return _make_user


@pytest.fixture
def auth_headers():
    """Return a function that gives the login header for a user.

    Example: client.get("/api/v1/auth/me", headers=auth_headers(user))
    """

    def _auth_headers(user: User) -> dict[str, str]:
        return {"Authorization": f"Bearer {create_access_token(user.id)}"}

    return _auth_headers
