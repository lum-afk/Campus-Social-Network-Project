"""Tests for the setup: health check and the shared error format."""

import pytest
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.errors import server_error_handler, validation_error_handler


def test_health_reports_backend_and_database_ok(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_unknown_route_uses_detail_format(client):
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


@pytest.fixture
def demo_client():
    """A tiny separate app with our error handlers, so tests do not add routes to the real one."""
    demo = FastAPI()
    demo.add_exception_handler(RequestValidationError, validation_error_handler)
    demo.add_exception_handler(Exception, server_error_handler)

    class Item(BaseModel):
        title: str

    @demo.post("/items")
    def create_item(item: Item):
        return item

    @demo.get("/search")
    def search(limit: int):
        return {"limit": limit}

    @demo.get("/crash")
    def crash():
        raise ValueError("secret internal detail")

    # raise_server_exceptions=False: answer like a real server instead of failing the test.
    return TestClient(demo, raise_server_exceptions=False)


def test_missing_field_becomes_one_detail_message(demo_client):
    response = demo_client.post("/items", json={})
    assert response.status_code == 422
    assert response.json() == {"detail": "title: Field required"}


def test_invalid_json_has_a_clear_message(demo_client):
    response = demo_client.post(
        "/items", content='{"title": ', headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json() == {"detail": "Request body must be valid JSON."}


def test_query_error_names_the_field_without_prefix(demo_client):
    response = demo_client.get("/search?limit=abc")
    assert response.status_code == 422
    assert response.json()["detail"].startswith("limit: ")


def test_crash_uses_detail_format_and_hides_internal_details(demo_client):
    response = demo_client.get("/crash")
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error."}
    assert "secret" not in response.text
