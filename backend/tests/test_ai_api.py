"""Integration tests for FR-08 discussion summarization."""

import pytest

from app.ai import router
from app.communities.models import Visibility
from app.communities.schemas import CommunityCreate
from app.communities.service import create_community
from app.posts.models import Audience, Comment, ContentStatus
from app.posts.schemas import PostCreate
from app.posts.service import create_post


@pytest.fixture
def provider_calls(monkeypatch):
    calls = []

    def fake_summary(text):
        calls.append(text)
        return "Students agreed to meet at the library."

    monkeypatch.setattr(router, "generate_summary", fake_summary)
    return calls


def test_summary_requires_authentication(client, provider_calls):
    response = client.post("/api/v1/posts/1/summary")
    assert response.status_code == 401
    assert provider_calls == []


def test_summary_success(client, session, make_user, auth_headers, provider_calls):
    user = make_user()
    post = create_post(session, user, PostCreate(body="<p>Library meeting</p>"))
    response = client.post(
        f"/api/v1/posts/{post.id}/summary",
        headers=auth_headers(user),
    )
    assert response.status_code == 200
    assert response.json()["ai_generated"] is True
    assert response.json()["post_id"] == post.id
    assert response.json()["summary"] == "Students agreed to meet at the library."
    assert provider_calls == ["Post: Library meeting"]
    session.refresh(post)
    assert post.body == "<p>Library meeting</p>"


def test_summary_rejects_private_discussion(
    client, session, make_user, auth_headers, provider_calls
):
    author = make_user()
    outsider = make_user()
    community = create_community(
        session,
        author,
        CommunityCreate(name="Private Club", visibility=Visibility.RESTRICTED),
    )
    post = create_post(
        session,
        author,
        PostCreate(
            body="<p>Confidential discussion</p>",
            audience=Audience.COMMUNITY,
            community_id=community.id,
        ),
    )
    response = client.post(
        f"/api/v1/posts/{post.id}/summary",
        headers=auth_headers(outsider),
    )
    assert response.status_code == 404
    assert provider_calls == []


@pytest.mark.parametrize("status", [ContentStatus.HIDDEN, ContentStatus.DELETED])
def test_summary_rejects_unpublished_posts(
    client, session, make_user, auth_headers, provider_calls, status
):
    user = make_user()
    post = create_post(session, user, PostCreate(body="<p>Unavailable</p>"))
    post.status = status
    session.add(post)
    session.commit()
    response = client.post(
        f"/api/v1/posts/{post.id}/summary",
        headers=auth_headers(user),
    )
    assert response.status_code == 404
    assert provider_calls == []


def test_summary_excludes_hidden_and_deleted_comments(
    client, session, make_user, auth_headers, provider_calls
):
    user = make_user()
    post = create_post(session, user, PostCreate(body="<p>Meeting</p>"))
    for body, status in [
        ("Visible comment", ContentStatus.PUBLISHED),
        ("Hidden secret", ContentStatus.HIDDEN),
        ("Deleted secret", ContentStatus.DELETED),
    ]:
        session.add(
            Comment(
                post_id=post.id,
                author_id=user.id,
                body=body,
                status=status,
            )
        )
    session.commit()
    response = client.post(
        f"/api/v1/posts/{post.id}/summary",
        headers=auth_headers(user),
    )
    assert response.status_code == 200
    assert len(provider_calls) == 1
    assert "Visible comment" in provider_calls[0]
    assert "Hidden secret" not in provider_calls[0]
    assert "Deleted secret" not in provider_calls[0]
