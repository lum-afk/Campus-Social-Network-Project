"""Integration tests for the report and appeal lifecycle."""

from datetime import timedelta

import pytest

from app.auth.models import GlobalRole, utc_now
from app.moderation.models import ModerationDecision
from app.posts.models import ContentStatus, Post


@pytest.fixture
def case(client, session, make_user, auth_headers):
    author = make_user()
    reporter = make_user()
    moderator = make_user(role=GlobalRole.MODERATOR)
    reviewer = make_user(role=GlobalRole.MODERATOR)
    post = Post(author_id=author.id, body="Example")
    session.add(post)
    session.commit()
    session.refresh(post)
    root = "/api/v1/moderation"
    report = client.post(
        root + "/reports",
        headers=auth_headers(reporter),
        json={"post_id": post.id, "reason": "Review"},
    )
    assert report.status_code == 201
    decision = client.post(
        root + f"/reports/{report.json()['id']}/decision",
        headers=auth_headers(moderator),
        json={"action": "hide", "reason": "Policy"},
    )
    assert decision.status_code == 200
    return root, post, decision.json()["id"], author, reporter, moderator, reviewer


def test_appeal_lifecycle(case, client, session, auth_headers):
    root, post, decision_id, author, reporter, moderator, reviewer = case
    session.refresh(post)
    assert post.status == ContentStatus.HIDDEN
    data = {"decision_id": decision_id, "reason": "Please reconsider"}
    assert (
        client.post(root + "/appeals", headers=auth_headers(reporter), json=data).status_code == 403
    )
    response = client.post(root + "/appeals", headers=auth_headers(author), json=data)
    assert response.status_code == 201
    assert (
        client.post(root + "/appeals", headers=auth_headers(author), json=data).status_code == 409
    )
    url = root + f"/appeals/{response.json()['id']}"
    review = {"outcome": "overturned", "reason": "Evidence reviewed"}
    assert client.patch(url, headers=auth_headers(moderator), json=review).status_code == 403
    assert client.patch(url, headers=auth_headers(reporter), json=review).status_code == 403
    assert client.patch(url, headers=auth_headers(reviewer), json=review).status_code == 200
    session.refresh(post)
    assert post.status == ContentStatus.PUBLISHED
    assert client.patch(url, headers=auth_headers(reviewer), json=review).status_code == 409


def test_expired_appeal(case, client, session, auth_headers):
    root, _, decision_id, author, *_ = case
    decision = session.get(ModerationDecision, decision_id)
    decision.created_at = utc_now() - timedelta(days=8)
    session.add(decision)
    session.commit()
    response = client.post(
        root + "/appeals",
        headers=auth_headers(author),
        json={"decision_id": decision_id, "reason": "Review"},
    )
    assert response.status_code == 422


def test_escalation_and_private_appeals(case, client, session, make_user, auth_headers):
    root, post, decision_id, author, reporter, _, reviewer = case
    admin = make_user(role=GlobalRole.ADMIN)
    unverified = make_user(role=GlobalRole.MODERATOR, verified=False)
    response = client.post(
        root + "/appeals",
        headers=auth_headers(author),
        json={"decision_id": decision_id, "reason": "Review"},
    )
    assert response.status_code == 201
    url = root + f"/appeals/{response.json()['id']}"
    for user in (reporter, admin):
        result = client.get(root + "/appeals", headers=auth_headers(user))
        assert result.status_code == 200
        assert result.json() == []

    result = client.get(root + "/appeals", headers=auth_headers(unverified))
    assert result.status_code == 401
    assert (
        client.patch(
            url, headers=auth_headers(admin), json={"outcome": "overturned", "reason": "Review"}
        ).status_code
        == 403
    )
    assert (
        client.patch(
            url, headers=auth_headers(reviewer), json={"outcome": "escalated", "reason": "Review"}
        ).status_code
        == 200
    )
    assert (
        client.patch(
            url, headers=auth_headers(reviewer), json={"outcome": "overturned", "reason": "Review"}
        ).status_code
        == 403
    )
    assert (
        client.patch(
            url, headers=auth_headers(admin), json={"outcome": "upheld", "reason": "Review"}
        ).status_code
        == 200
    )
    session.refresh(post)
    assert post.status == ContentStatus.HIDDEN


def test_moderation_decision_audit_record(case, session):
    from app.moderation.models import ModerationAction, Report

    _, post, decision_id, _, reporter, moderator, _ = case
    decision = session.get(ModerationDecision, decision_id)

    assert decision is not None
    assert decision.moderator_id == moderator.id
    assert decision.action == ModerationAction.HIDE
    assert decision.reason == "Policy"
    assert decision.created_at is not None

    report = session.get(Report, decision.report_id)
    assert report is not None
    assert report.post_id == post.id
    assert report.reporter_id == reporter.id
