"""Tests for FR-01: registration, email verification, login and access control."""

import pytest
from fastapi import HTTPException
from sqlmodel import select

from app.auth.models import GlobalRole, User
from app.core.config import settings
from app.core.deps import require_role

REGISTER = "/api/v1/auth/register"
VERIFY = "/api/v1/auth/verify"
LOGIN = "/api/v1/auth/login"
ME = "/api/v1/auth/me"


@pytest.fixture(autouse=True)
def university_domain(monkeypatch):
    """Use a fixed approved domain in every test, whatever the local .env says."""
    monkeypatch.setattr(settings, "allowed_email_domains", "university.example")


def register(client, email="layla@university.example", password="CampusPass123"):
    """Send a registration request for a fictional student."""
    return client.post(
        REGISTER, json={"email": email, "display_name": "Layla", "password": password}
    )


def test_fr01_student_can_register_verify_and_log_in(client):
    response = register(client)
    assert response.status_code == 201
    body = response.json()
    assert body["is_verified"] is False
    assert "password_hash" not in body

    assert client.post(VERIFY, json={"token": body["verification_token"]}).status_code == 200

    response = client.post(
        LOGIN, json={"email": "layla@university.example", "password": "CampusPass123"}
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    response = client.get(ME, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "layla@university.example"
    assert response.json()["global_role"] == "student"


def test_fr01_unapproved_domain_is_rejected(client):
    response = register(client, email="layla@gmail.com")
    assert response.status_code == 422
    assert response.json() == {"detail": "Use your university email address."}


def test_fr01_password_is_stored_only_as_hash(client, session):
    register(client)
    user = session.exec(select(User)).one()
    assert user.password_hash != "CampusPass123"
    assert user.password_hash.startswith("$2b$")


def test_fr01_duplicate_email_is_rejected(client):
    assert register(client).status_code == 201
    assert register(client, email="Layla@University.Example").status_code == 409


def test_fr01_invalid_credentials_are_rejected(client, make_user):
    user = make_user()
    wrong_password = client.post(LOGIN, json={"email": user.email, "password": "WrongPass999"})
    unknown_email = client.post(
        LOGIN, json={"email": "nobody@university.example", "password": "CampusPass123"}
    )
    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert "access_token" not in wrong_password.json()


def test_fr01_unverified_user_cannot_log_in(client):
    register(client)
    response = client.post(
        LOGIN, json={"email": "layla@university.example", "password": "CampusPass123"}
    )
    assert response.status_code == 403


def test_fr01_unverified_user_cannot_use_protected_endpoint(client, make_user, auth_headers):
    user = make_user(verified=False)
    assert client.get(ME, headers=auth_headers(user)).status_code == 401


def test_fr01_protected_endpoint_requires_valid_token(client):
    assert client.get(ME).status_code == 401
    assert client.get(ME, headers={"Authorization": "Bearer fake-token"}).status_code == 401


def test_fr01_expired_token_is_rejected(client, make_user, auth_headers, monkeypatch):
    user = make_user()
    monkeypatch.setattr(settings, "access_token_minutes", -1)
    assert client.get(ME, headers=auth_headers(user)).status_code == 401


def test_fr01_verification_token_works_only_once(client):
    token = register(client).json()["verification_token"]
    assert client.post(VERIFY, json={"token": token}).status_code == 200
    assert client.post(VERIFY, json={"token": token}).status_code == 404


def test_fr01_password_length_limits(client):
    def status_for(number, password):
        email = f"student{number}@university.example"
        return register(client, email=email, password=password).status_code

    assert status_for(1, "a" * 7) == 422
    assert status_for(2, "a" * 8) == 201
    assert status_for(3, "a" * 64) == 201
    assert status_for(4, "a" * 65) == 422
    assert status_for(5, "😀" * 20) == 422


def test_fr01_me_shows_role_but_never_password_hash(client, make_user, auth_headers):
    moderator = make_user(role=GlobalRole.MODERATOR)
    body = client.get(ME, headers=auth_headers(moderator)).json()
    assert body["global_role"] == "moderator"
    assert "password_hash" not in body


def test_fr01_require_role_refuses_wrong_role(make_user):
    student = make_user()
    with pytest.raises(HTTPException) as error:
        require_role(student, GlobalRole.ADMIN)
    assert error.value.status_code == 403

    admin = make_user(role=GlobalRole.ADMIN)
    require_role(admin, GlobalRole.ADMIN)


def test_fr01_email_with_two_at_signs_is_rejected(client):
    response = register(client, email="omar@gmail.com@university.example")
    assert response.status_code == 422
