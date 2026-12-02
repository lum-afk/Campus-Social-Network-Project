"""Shared test setup: every test gets a fresh, empty database.

A fresh database per test means tests never depend on each other's data
(lecture 10: fixtures and isolation).
"""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.database import create_tables, get_session, make_engine
from app.main import app


@pytest.fixture
def session(tmp_path):
    """A database session on a temporary SQLite file that pytest deletes afterwards."""
    test_engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    create_tables(test_engine)
    with Session(test_engine) as test_session:
        yield test_session


@pytest.fixture
def client(session):
    """A test client whose requests use the temporary database instead of sila.db."""
    # In tests, swap the real database session for the temporary one.
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()
