"""Tests for the draft REST endpoints (FR-04, US-02)."""

import pytest

from app.drafts.service import save_draft

API = "/api/v1"


@pytest.fixture
def club(client, make_user, auth_headers):
    """An open community with an organizer, an ordinary member and an outsider."""
    organizer, member, outsider = make_user(), make_user(), make_user()
    response = client.post(
        f"{API}/communities",
        json={"name": "Robotics Club", "description": "Robots", "visibility": "open"},
        headers=auth_headers(organizer),
    )
    community_id = response.json()["id"]
    client.post(f"{API}/communities/{community_id}/memberships", headers=auth_headers(member))
    return {"id": community_id, "organizer": organizer, "member": member, "outsider": outsider}


def create_draft(client, auth_headers, club, title="Spring fair"):
    response = client.post(
        f"{API}/drafts",
        json={"community_id": club["id"], "title": title},
        headers=auth_headers(club["organizer"]),
    )
    return response.json()


def test_fr04_organizer_creates_draft_at_version_1(client, auth_headers, club):
    response = client.post(
        f"{API}/drafts",
        json={"community_id": club["id"], "title": "  Spring fair  "},
        headers=auth_headers(club["organizer"]),
    )
    assert response.status_code == 201
    draft = response.json()
    assert draft["title"] == "Spring fair"
    assert draft["version"] == 1
    assert draft["status"] == "editing"
    assert draft["body"] == ""


def test_fr04_create_draft_requires_login(client, club):
    response = client.post(f"{API}/drafts", json={"community_id": club["id"], "title": "x"})
    assert response.status_code == 401


def test_fr04_member_who_is_not_organizer_cannot_create_draft(client, auth_headers, club):
    response = client.post(
        f"{API}/drafts",
        json={"community_id": club["id"], "title": "x"},
        headers=auth_headers(club["member"]),
    )
    assert response.status_code == 403


def test_fr04_create_draft_in_missing_community_returns_404(client, auth_headers, club):
    response = client.post(
        f"{API}/drafts",
        json={"community_id": 999, "title": "x"},
        headers=auth_headers(club["organizer"]),
    )
    assert response.status_code == 404


def test_fr04_empty_title_is_rejected(client, auth_headers, club):
    response = client.post(
        f"{API}/drafts",
        json={"community_id": club["id"], "title": "   "},
        headers=auth_headers(club["organizer"]),
    )
    assert response.status_code == 422


def test_fr04_list_shows_only_drafts_of_communities_i_organize(client, auth_headers, club):
    create_draft(client, auth_headers, club)

    mine = client.get(f"{API}/drafts", headers=auth_headers(club["organizer"]))
    theirs = client.get(f"{API}/drafts", headers=auth_headers(club["member"]))

    assert [d["title"] for d in mine.json()] == ["Spring fair"]
    assert theirs.json() == []


def test_fr04_organized_communities_lists_only_where_i_am_organizer(client, auth_headers, club):
    mine = client.get(f"{API}/drafts/communities", headers=auth_headers(club["organizer"]))
    theirs = client.get(f"{API}/drafts/communities", headers=auth_headers(club["member"]))
    assert mine.json() == [{"id": club["id"], "name": "Robotics Club"}]
    assert theirs.json() == []


@pytest.mark.parametrize("who", ["member", "outsider"])
def test_fr04_non_organizers_cannot_read_a_draft(client, auth_headers, club, who):
    draft = create_draft(client, auth_headers, club)
    response = client.get(f"{API}/drafts/{draft['id']}", headers=auth_headers(club[who]))
    # Same answer as a missing draft, so outsiders cannot learn that it exists.
    assert response.status_code == 404


def test_fr04_missing_draft_returns_404(client, auth_headers, club):
    response = client.get(f"{API}/drafts/999", headers=auth_headers(club["organizer"]))
    assert response.status_code == 404


def test_fr04_publish_creates_a_post_and_makes_draft_read_only(client, session, auth_headers, club):
    draft = create_draft(client, auth_headers, club)
    save_draft(session, draft["id"], 1, "<p>Fair on <strong>Friday</strong></p>")

    response = client.post(
        f"{API}/drafts/{draft['id']}/publish",
        json={"version": 2, "audience": "university"},
        headers=auth_headers(club["organizer"]),
    )

    assert response.status_code == 201
    result = response.json()
    assert result["status"] == "published"
    post = client.get(f"{API}/posts/{result['post_id']}", headers=auth_headers(club["outsider"]))
    assert post.status_code == 200
    assert post.json()["body"] == "<p>Fair on <strong>Friday</strong></p>"


def test_fr04_publishing_twice_returns_the_same_post(client, session, auth_headers, club):
    draft = create_draft(client, auth_headers, club)
    save_draft(session, draft["id"], 1, "<p>Hello</p>")
    url = f"{API}/drafts/{draft['id']}/publish"
    headers = auth_headers(club["organizer"])

    first = client.post(url, json={"version": 2}, headers=headers)
    second = client.post(url, json={"version": 2}, headers=headers)

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["post_id"] == first.json()["post_id"]


def test_fr04_publishing_an_outdated_version_is_refused(client, session, auth_headers, club):
    draft = create_draft(client, auth_headers, club)
    save_draft(session, draft["id"], 1, "<p>First</p>")
    save_draft(session, draft["id"], 2, "<p>Second</p>")  # someone saved again: now version 3

    response = client.post(
        f"{API}/drafts/{draft['id']}/publish",
        json={"version": 2},
        headers=auth_headers(club["organizer"]),
    )
    assert response.status_code == 409


def test_fr04_empty_draft_cannot_be_published(client, auth_headers, club):
    draft = create_draft(client, auth_headers, club)
    response = client.post(
        f"{API}/drafts/{draft['id']}/publish",
        json={"version": 1},
        headers=auth_headers(club["organizer"]),
    )
    assert response.status_code == 422


def test_fr04_member_cannot_publish(client, session, auth_headers, club):
    draft = create_draft(client, auth_headers, club)
    save_draft(session, draft["id"], 1, "<p>Hello</p>")
    response = client.post(
        f"{API}/drafts/{draft['id']}/publish",
        json={"version": 2},
        headers=auth_headers(club["member"]),
    )
    assert response.status_code == 404
