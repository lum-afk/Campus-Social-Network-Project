"""Tests for the setup: health check and the shared error format."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.errors import validation_error_handler


def test_health_reports_backend_and_database_ok(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_unknown_route_uses_detail_format(client):
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


def test_validation_error_becomes_one_detail_message():
    # A tiny separate app, so this test does not add routes to the real one.
    demo = FastAPI()
    demo.add_exception_handler(RequestValidationError, validation_error_handler)

    class Item(BaseModel):
        title: str

    @demo.post("/items")
    def create_item(item: Item):
        return item

    response = TestClient(demo).post("/items", json={})
    assert response.status_code == 422
    assert response.json() == {"detail": "title: Field required"}
