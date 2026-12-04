"""HTTP integration tests for FR-03, FR-05 and FR-06."""

from app.communities.models import Visibility
from app.communities.schemas import CommunityCreate
from app.communities.service import (
    approve_membership,
    create_community,
    join_community,
)
from app.posts.models import Audience
from app.posts.schemas import PostCreate
from app.posts.service import create_post

POSTS_URL = "/api/v1/posts"


def test_fr03_api_requires_authentication(client):
    """Unauthenticated users cannot access posts."""
    response = client.get(POSTS_URL)

    assert response.status_code == 401


def test_fr03_api_can_create_post(client, make_user, auth_headers):
    """A verified student can publish a post through the API."""
    user = make_user()

    response = client.post(
        POSTS_URL,
        headers=auth_headers(user),
        json={"body": "<p>Hello everyone!</p>"},
    )

    assert response.status_code == 201

    data = response.json()

    assert data["body"] == "<p>Hello everyone!</p>"
    assert data["author_id"] == user.id
    assert data["author_name"] == user.display_name
    assert data["audience"] == "university"
    assert data["like_count"] == 0
    assert data["comment_count"] == 0
    assert data["liked_by_me"] is False
    assert "password_hash" not in data


def test_fr03_api_sanitizes_post(client, make_user, auth_headers):
    """Unsafe HTML is removed before a post is returned."""
    user = make_user()

    response = client.post(
        POSTS_URL,
        headers=auth_headers(user),
        json={"body": "<p>Hello</p><script>alert(1)</script>"},
    )

    assert response.status_code == 201
    assert response.json()["body"] == "<p>Hello</p>"


def test_fr03_api_rejects_empty_post(client, make_user, auth_headers):
    """Empty posts return a validation error."""
    user = make_user()

    response = client.post(
        POSTS_URL,
        headers=auth_headers(user),
        json={"body": "<p> </p>"},
    )

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


def test_fr03_api_rejects_author_impersonation(client, make_user, auth_headers):
    """Students cannot supply a different author's ID."""
    user = make_user()

    response = client.post(
        POSTS_URL,
        headers=auth_headers(user),
        json={
            "body": "<p>Hello</p>",
            "author_id": 999,
        },
    )

    assert response.status_code == 422


def test_fr03_api_returns_feed(client, session, make_user, auth_headers):
    """Published posts are returned through the feed endpoint."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    response = client.get(POSTS_URL, headers=auth_headers(user))

    assert response.status_code == 200
    assert response.json()[0]["post_id"] == post.id


def test_fr03_api_can_read_single_post(client, session, make_user, auth_headers):
    """A visible post can be retrieved by its ID."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    response = client.get(
        f"{POSTS_URL}/{post.id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["post_id"] == post.id


def test_fr03_api_author_can_edit(client, session, make_user, auth_headers):
    """An author can edit their own post through the API."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Original</p>"))

    response = client.patch(
        f"{POSTS_URL}/{post.id}",
        headers=auth_headers(user),
        json={"body": "<p>Updated</p>"},
    )

    assert response.status_code == 200
    assert response.json()["body"] == "<p>Updated</p>"


def test_fr03_api_non_author_cannot_edit(client, session, make_user, auth_headers):
    """Students cannot edit someone else's post."""
    author = make_user()
    outsider = make_user()

    post = create_post(session, author, PostCreate(body="<p>Hello</p>"))

    response = client.patch(
        f"{POSTS_URL}/{post.id}",
        headers=auth_headers(outsider),
        json={"body": "<p>Changed</p>"},
    )

    assert response.status_code == 403


def test_fr03_api_author_can_delete(client, session, make_user, auth_headers):
    """Deleted posts are no longer available."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    headers = auth_headers(user)
    url = f"{POSTS_URL}/{post.id}"

    response = client.delete(url, headers=headers)

    assert response.status_code == 204
    assert response.content == b""

    response = client.get(url, headers=headers)

    assert response.status_code == 404


def test_fr05_api_private_post_is_protected(client, session, make_user, auth_headers):
    """Restricted posts are excluded from unauthorized requests."""
    author = make_user()
    outsider = make_user()

    community = create_community(
        session,
        author,
        CommunityCreate(
            name="Private Club",
            visibility=Visibility.RESTRICTED,
        ),
    )

    post = create_post(
        session,
        author,
        PostCreate(
            body="<p>Private content</p>",
            audience=Audience.COMMUNITY,
            community_id=community.id,
        ),
    )

    headers = auth_headers(outsider)

    response = client.get(f"{POSTS_URL}/{post.id}", headers=headers)

    assert response.status_code == 404

    response = client.get(POSTS_URL, headers=headers)

    assert response.status_code == 200
    assert response.json() == []


def test_fr06_api_like_and_unlike(client, session, make_user, auth_headers):
    """Like requests update the active like count correctly."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    headers = auth_headers(user)
    url = f"{POSTS_URL}/{post.id}/likes/me"

    response = client.put(url, headers=headers)

    assert response.status_code == 200
    assert response.json()["liked"] is True
    assert response.json()["like_count"] == 1

    response = client.put(url, headers=headers)

    assert response.status_code == 200
    assert response.json()["like_count"] == 1

    response = client.delete(url, headers=headers)

    assert response.status_code == 200
    assert response.json()["liked"] is False
    assert response.json()["like_count"] == 0


def test_fr06_api_can_create_and_read_comments(client, session, make_user, auth_headers):
    """Students can publish and retrieve plain-text comments."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    headers = auth_headers(user)
    url = f"{POSTS_URL}/{post.id}/comments"

    response = client.post(
        url,
        headers=headers,
        json={"body": "Nice post!"},
    )

    assert response.status_code == 201
    assert response.json()["body"] == "Nice post!"
    assert response.json()["post_id"] == post.id
    assert "comment_id" in response.json()

    response = client.get(url, headers=headers)

    assert response.status_code == 200
    assert len(response.json()) == 1

    response = client.get(f"{POSTS_URL}/{post.id}", headers=headers)

    assert response.json()["comment_count"] == 1


def test_fr06_api_rejects_long_comments(client, session, make_user, auth_headers):
    """Comments above 500 characters are rejected."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    response = client.post(
        f"{POSTS_URL}/{post.id}/comments",
        headers=auth_headers(user),
        json={"body": "a" * 501},
    )

    assert response.status_code == 422


def test_fr06_api_repeated_unlike_is_safe(client, session, make_user, auth_headers):
    """Repeated unlike requests leave the post unliked."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    headers = auth_headers(user)
    url = f"{POSTS_URL}/{post.id}/likes/me"

    for _ in range(2):
        response = client.delete(url, headers=headers)

        assert response.status_code == 200
        assert response.json()["liked"] is False
        assert response.json()["like_count"] == 0


def test_fr03_api_non_author_cannot_delete(client, session, make_user, auth_headers):
    """Students cannot delete another student's post."""
    author = make_user()
    outsider = make_user()

    post = create_post(session, author, PostCreate(body="<p>Hello</p>"))

    response = client.delete(
        f"{POSTS_URL}/{post.id}",
        headers=auth_headers(outsider),
    )

    assert response.status_code == 403


def test_fr06_api_private_interactions_are_blocked(client, session, make_user, auth_headers):
    """Unauthorized users cannot interact with private posts."""
    author = make_user()
    outsider = make_user()

    community = create_community(
        session,
        author,
        CommunityCreate(
            name="Private Club",
            visibility=Visibility.RESTRICTED,
        ),
    )

    post = create_post(
        session,
        author,
        PostCreate(
            body="<p>Private content</p>",
            audience=Audience.COMMUNITY,
            community_id=community.id,
        ),
    )

    headers = auth_headers(outsider)
    url = f"{POSTS_URL}/{post.id}"

    assert client.put(f"{url}/likes/me", headers=headers).status_code == 404

    assert client.delete(f"{url}/likes/me", headers=headers).status_code == 404

    assert client.get(f"{url}/comments", headers=headers).status_code == 404

    assert (
        client.post(
            f"{url}/comments",
            headers=headers,
            json={"body": "Hello"},
        ).status_code
        == 404
    )


def test_available_communities_requires_authentication(client):
    """Only authenticated students can retrieve available communities."""
    response = client.get(f"{POSTS_URL}/available-communities")

    assert response.status_code == 401


def test_available_communities_only_includes_approved_memberships(
    client, session, make_user, auth_headers
):
    """Only communities with approved membership are returned."""
    student = make_user()
    organizer = make_user()

    owned = create_community(
        session,
        student,
        CommunityCreate(name="Student Club"),
    )

    open_community = create_community(
        session,
        organizer,
        CommunityCreate(
            name="Open Club",
            visibility=Visibility.OPEN,
        ),
    )

    restricted = create_community(
        session,
        organizer,
        CommunityCreate(
            name="Restricted Club",
            visibility=Visibility.RESTRICTED,
        ),
    )

    create_community(
        session,
        organizer,
        CommunityCreate(name="Unjoined Club"),
    )

    join_community(session, student, open_community)
    join_community(session, student, restricted)

    response = client.get(
        f"{POSTS_URL}/available-communities",
        headers=auth_headers(student),
    )

    assert response.status_code == 200

    ids = {community["id"] for community in response.json()}

    assert ids == {owned.id, open_community.id}


def test_available_communities_includes_newly_approved_member(
    client, session, make_user, auth_headers
):
    """A restricted community becomes available after approval."""
    organizer = make_user()
    student = make_user()

    community = create_community(
        session,
        organizer,
        CommunityCreate(
            name="Restricted Club",
            visibility=Visibility.RESTRICTED,
        ),
    )

    membership = join_community(session, student, community)

    approve_membership(session, membership)

    response = client.get(
        f"{POSTS_URL}/available-communities",
        headers=auth_headers(student),
    )

    assert response.status_code == 200

    ids = {item["id"] for item in response.json()}

    assert community.id in ids
