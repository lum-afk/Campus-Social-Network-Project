"""Tests for FR-02: communities, memberships, organizer approval and official status."""

from app.auth.models import GlobalRole
from app.communities import service
from app.communities.models import Community

COMMUNITIES = "/api/v1/communities"
OFFICIAL = "/api/v1/official-requests"


def create(client, headers, name="Chess Club", visibility="open"):
    """Create a community as the user in the headers."""
    body = {"name": name, "description": "Weekly games.", "visibility": visibility}
    return client.post(COMMUNITIES, json=body, headers=headers)


def make_community(client, make_user, auth_headers, visibility="open"):
    """Create a community with a new organizer, and return both."""
    organizer = make_user()
    community = create(client, auth_headers(organizer), visibility=visibility).json()
    return organizer, community


def test_fr02_student_can_create_community_and_becomes_organizer(
    client, session, make_user, auth_headers
):
    student = make_user()
    response = create(client, auth_headers(student))
    assert response.status_code == 201
    assert response.json()["is_official"] is False
    assert service.is_organizer(session, student.id, response.json()["id"])


def test_fr02_create_community_requires_login(client):
    assert create(client, headers={}).status_code == 401


def test_fr02_duplicate_community_name_is_rejected(client, make_user, auth_headers):
    headers = auth_headers(make_user())
    assert create(client, headers, name="Chess Club").status_code == 201
    assert create(client, headers, name="chess club").status_code == 409


def test_fr02_too_short_community_name_is_rejected(client, make_user, auth_headers):
    headers = auth_headers(make_user())
    assert create(client, headers, name="ab").status_code == 422
    assert create(client, headers, name="   ab   ").status_code == 422


def test_fr02_student_can_list_communities(client, make_user, auth_headers):
    headers = auth_headers(make_user())
    create(client, headers, name="Robotics Society")
    create(client, headers, name="Art Club")
    response = client.get(COMMUNITIES, headers=headers)
    assert response.status_code == 200
    assert [c["name"] for c in response.json()] == ["Art Club", "Robotics Society"]


def test_fr02_join_open_community_immediately(client, session, make_user, auth_headers):
    _, community = make_community(client, make_user, auth_headers, "open")
    student = make_user()
    url = f"{COMMUNITIES}/{community['id']}/memberships"
    response = client.post(url, headers=auth_headers(student))
    assert response.status_code == 201
    assert response.json()["status"] == "approved"
    assert service.is_approved_member(session, student.id, community["id"])


def test_fr02_join_restricted_community_creates_pending_request(
    client, session, make_user, auth_headers
):
    _, community = make_community(client, make_user, auth_headers, "restricted")
    student = make_user()
    url = f"{COMMUNITIES}/{community['id']}/memberships"
    response = client.post(url, headers=auth_headers(student))
    assert response.status_code == 201
    assert response.json()["status"] == "pending"
    assert not service.is_approved_member(session, student.id, community["id"])


def test_fr02_joining_twice_is_rejected(client, make_user, auth_headers):
    _, community = make_community(client, make_user, auth_headers, "restricted")
    headers = auth_headers(make_user())
    url = f"{COMMUNITIES}/{community['id']}/memberships"
    assert client.post(url, headers=headers).status_code == 201
    assert client.post(url, headers=headers).status_code == 409


def test_fr02_organizer_can_approve_membership_request(client, make_user, auth_headers):
    organizer, community = make_community(client, make_user, auth_headers, "restricted")
    student = make_user()
    url = f"{COMMUNITIES}/{community['id']}/memberships"
    client.post(url, headers=auth_headers(student))

    response = client.patch(
        f"{url}/{student.id}", json={"status": "approved"}, headers=auth_headers(organizer)
    )
    assert response.status_code == 200
    assert response.json()["status"] == "approved"


def test_fr02_non_organizer_cannot_approve_membership_request(
    client, session, make_user, auth_headers
):
    _, community = make_community(client, make_user, auth_headers, "restricted")
    student, outsider = make_user(), make_user()
    url = f"{COMMUNITIES}/{community['id']}/memberships"
    client.post(url, headers=auth_headers(student))

    response = client.patch(
        f"{url}/{student.id}", json={"status": "approved"}, headers=auth_headers(outsider)
    )
    assert response.status_code == 403
    assert not service.is_approved_member(session, student.id, community["id"])


def test_fr02_organizer_can_reject_request_and_student_may_ask_again(
    client, session, make_user, auth_headers
):
    organizer, community = make_community(client, make_user, auth_headers, "restricted")
    student = make_user()
    url = f"{COMMUNITIES}/{community['id']}/memberships"
    client.post(url, headers=auth_headers(student))

    response = client.delete(f"{url}/{student.id}", headers=auth_headers(organizer))
    assert response.status_code == 204
    assert service.get_membership(session, student.id, community["id"]) is None
    assert client.post(url, headers=auth_headers(student)).status_code == 201


def test_fr02_only_organizer_can_list_memberships(client, make_user, auth_headers):
    organizer, community = make_community(client, make_user, auth_headers, "restricted")
    student = make_user()
    url = f"{COMMUNITIES}/{community['id']}/memberships"
    client.post(url, headers=auth_headers(student))

    response = client.get(url, headers=auth_headers(organizer))
    assert response.status_code == 200
    assert student.display_name in [m["display_name"] for m in response.json()]
    assert client.get(url, headers=auth_headers(student)).status_code == 403


def test_fr02_restricted_content_hidden_until_membership_approved(
    client, session, make_user, auth_headers
):
    organizer, community = make_community(client, make_user, auth_headers, "restricted")
    student = make_user()
    url = f"{COMMUNITIES}/{community['id']}/memberships"
    client.post(url, headers=auth_headers(student))
    restricted = session.get(Community, community["id"])
    assert not service.can_view_community_content(session, student.id, restricted)

    client.patch(
        f"{url}/{student.id}", json={"status": "approved"}, headers=auth_headers(organizer)
    )
    assert service.can_view_community_content(session, student.id, restricted)


def test_fr02_open_community_content_visible_to_every_verified_user(
    client, session, make_user, auth_headers
):
    _, community = make_community(client, make_user, auth_headers, "open")
    outsider = make_user()
    open_community = session.get(Community, community["id"])
    assert service.can_view_community_content(session, outsider.id, open_community)


def test_fr02_admin_approves_official_status(client, make_user, auth_headers):
    organizer, community = make_community(client, make_user, auth_headers)
    admin = make_user(role=GlobalRole.ADMIN)
    response = client.post(
        f"{COMMUNITIES}/{community['id']}/official-requests",
        json={"reason": "We run the chess tournament."},
        headers=auth_headers(organizer),
    )
    assert response.status_code == 201
    request_id = response.json()["id"]

    waiting = client.get(OFFICIAL, headers=auth_headers(admin)).json()
    assert [r["id"] for r in waiting] == [request_id]

    response = client.patch(
        f"{OFFICIAL}/{request_id}", json={"status": "approved"}, headers=auth_headers(admin)
    )
    assert response.status_code == 200
    details = client.get(f"{COMMUNITIES}/{community['id']}", headers=auth_headers(admin))
    assert details.json()["is_official"] is True


def test_fr02_only_admin_can_decide_official_status(client, make_user, auth_headers):
    organizer, community = make_community(client, make_user, auth_headers)
    moderator = make_user(role=GlobalRole.MODERATOR)
    request_id = client.post(
        f"{COMMUNITIES}/{community['id']}/official-requests",
        json={"reason": "We run the chess tournament."},
        headers=auth_headers(organizer),
    ).json()["id"]

    for user in [organizer, moderator]:
        response = client.patch(
            f"{OFFICIAL}/{request_id}", json={"status": "approved"}, headers=auth_headers(user)
        )
        assert response.status_code == 403
    assert client.get(OFFICIAL, headers=auth_headers(organizer)).status_code == 403
    details = client.get(f"{COMMUNITIES}/{community['id']}", headers=auth_headers(organizer))
    assert details.json()["is_official"] is False


def test_fr02_non_organizer_cannot_request_official_status(client, make_user, auth_headers):
    _, community = make_community(client, make_user, auth_headers)
    response = client.post(
        f"{COMMUNITIES}/{community['id']}/official-requests",
        json={"reason": "Please make us official."},
        headers=auth_headers(make_user()),
    )
    assert response.status_code == 403


def test_fr02_admin_can_reject_official_request_only_once(client, make_user, auth_headers):
    organizer, community = make_community(client, make_user, auth_headers)
    admin_headers = auth_headers(make_user(role=GlobalRole.ADMIN))
    request_id = client.post(
        f"{COMMUNITIES}/{community['id']}/official-requests",
        json={"reason": "We run the chess tournament."},
        headers=auth_headers(organizer),
    ).json()["id"]

    url = f"{OFFICIAL}/{request_id}"
    first = client.patch(url, json={"status": "rejected"}, headers=admin_headers)
    second = client.patch(url, json={"status": "approved"}, headers=admin_headers)
    assert first.status_code == 200
    assert second.status_code == 409
    details = client.get(f"{COMMUNITIES}/{community['id']}", headers=admin_headers)
    assert details.json()["is_official"] is False


def test_fr02_missing_community_returns_404(client, make_user, auth_headers):
    headers = auth_headers(make_user())
    assert client.get(f"{COMMUNITIES}/999", headers=headers).status_code == 404
    assert client.post(f"{COMMUNITIES}/999/memberships", headers=headers).status_code == 404
