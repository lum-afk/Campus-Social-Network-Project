"""Tests for the draft WebSocket channel (FR-04, US-02). Contract: docs/websocket.md.

They open real WebSocket connections with FastAPI's TestClient, so two "browsers"
can be connected to the same draft at once.
"""

import pytest
from fastapi import WebSocketDisconnect
from sqlmodel import select

from app.communities.models import CommunityRole, Membership
from app.core.security import create_access_token

API = "/api/v1"


@pytest.fixture
def draft_setup(client, session, make_user, auth_headers):
    """A community with two organizers (Amal, Bilal), a plain member (Chen) and one draft."""
    amal, bilal, chen = make_user(), make_user(), make_user()
    community = client.post(
        f"{API}/communities",
        json={"name": "Robotics Club", "description": "Robots", "visibility": "open"},
        headers=auth_headers(amal),
    ).json()
    for member in (bilal, chen):
        client.post(
            f"{API}/communities/{community['id']}/memberships", headers=auth_headers(member)
        )
    # The app has no endpoint to promote a member yet, so the test makes Bilal an organizer.
    set_role(session, bilal.id, community["id"], CommunityRole.ORGANIZER)
    draft = client.post(
        f"{API}/drafts",
        json={"community_id": community["id"], "title": "Spring fair"},
        headers=auth_headers(amal),
    ).json()
    return {"draft": draft, "community": community, "amal": amal, "bilal": bilal, "chen": chen}


def set_role(session, user_id, community_id, role):
    membership = session.exec(
        select(Membership).where(
            Membership.user_id == user_id, Membership.community_id == community_id
        )
    ).one()
    membership.role = role
    session.add(membership)
    session.commit()


def url(draft_id, user=None, token=None):
    if user is not None:
        token = create_access_token(user.id)
    return f"{API}/drafts/{draft_id}/events" + (f"?token={token}" if token else "")


def save(version, body):
    return {"type": "draft.save", "version": version, "body": body}


def assert_closed_with_1008(ws):
    with pytest.raises(WebSocketDisconnect) as closed:
        ws.receive_json()
    assert closed.value.code == 1008


def test_fr04_joining_sends_the_latest_version(client, draft_setup):
    draft = draft_setup["draft"]
    with client.websocket_connect(url(draft["id"], draft_setup["amal"])) as ws:
        assert ws.receive_json() == {
            "type": "draft.state",
            "draft_id": draft["id"],
            "body": "",
            "version": 1,
        }


def test_fr04_a_save_reaches_every_connected_organizer_live(client, draft_setup):
    draft_id = draft_setup["draft"]["id"]
    with (
        client.websocket_connect(url(draft_id, draft_setup["amal"])) as amal,
        client.websocket_connect(url(draft_id, draft_setup["bilal"])) as bilal,
    ):
        amal.receive_json()
        bilal.receive_json()

        amal.send_json(save(1, "<p>Fair on Friday</p>"))

        expected = {
            "type": "draft.saved",
            "draft_id": draft_id,
            "body": "<p>Fair on Friday</p>",
            "version": 2,
        }
        assert amal.receive_json() == expected
        assert bilal.receive_json() == expected


def test_fr04_a_save_from_an_old_version_gets_a_conflict(client, draft_setup):
    draft_id = draft_setup["draft"]["id"]
    with (
        client.websocket_connect(url(draft_id, draft_setup["amal"])) as amal,
        client.websocket_connect(url(draft_id, draft_setup["bilal"])) as bilal,
    ):
        amal.receive_json()
        bilal.receive_json()

        # Both started from version 1. Amal saves first and wins.
        amal.send_json(save(1, "<p>Amal's text</p>"))
        amal.receive_json()
        bilal.receive_json()  # Bilal sees Amal's version arrive live

        # Bilal still sends version 1: refused, nothing overwritten, newer text returned.
        bilal.send_json(save(1, "<p>Bilal's text</p>"))
        conflict = bilal.receive_json()
        assert conflict["type"] == "draft.conflict"
        assert conflict["version"] == 2
        assert conflict["body"] == "<p>Amal's text</p>"


def test_fr04_connection_without_token_is_refused(client, draft_setup):
    with client.websocket_connect(url(draft_setup["draft"]["id"])) as ws:
        assert ws.receive_json()["code"] == "unauthorized"
        assert_closed_with_1008(ws)


def test_fr04_connection_with_bad_token_is_refused(client, draft_setup):
    with client.websocket_connect(url(draft_setup["draft"]["id"], token="not-a-real-token")) as ws:
        assert ws.receive_json()["code"] == "unauthorized"
        assert_closed_with_1008(ws)


def test_fr04_member_who_is_not_organizer_is_refused(client, draft_setup):
    with client.websocket_connect(url(draft_setup["draft"]["id"], draft_setup["chen"])) as ws:
        assert ws.receive_json()["code"] == "forbidden"
        assert_closed_with_1008(ws)


def test_fr04_missing_draft_gets_the_same_answer_as_forbidden(client, draft_setup):
    with client.websocket_connect(url(999, draft_setup["amal"])) as ws:
        assert ws.receive_json()["code"] == "forbidden"
        assert_closed_with_1008(ws)


def test_fr04_user_who_loses_access_stops_receiving_and_is_disconnected(
    client, session, draft_setup
):
    draft_id = draft_setup["draft"]["id"]
    with (
        client.websocket_connect(url(draft_id, draft_setup["amal"])) as amal,
        client.websocket_connect(url(draft_id, draft_setup["bilal"])) as bilal,
    ):
        amal.receive_json()
        bilal.receive_json()

        # While connected, Bilal stops being an organizer.
        set_role(
            session, draft_setup["bilal"].id, draft_setup["community"]["id"], CommunityRole.MEMBER
        )
        amal.send_json(save(1, "<p>Secret plan</p>"))

        assert amal.receive_json()["type"] == "draft.saved"
        message = bilal.receive_json()
        assert message["code"] == "forbidden"  # an error, not the new text
        assert "Secret plan" not in str(message)
        assert_closed_with_1008(bilal)


def test_fr04_reconnecting_continues_from_the_latest_version(client, draft_setup):
    draft_id = draft_setup["draft"]["id"]
    with client.websocket_connect(url(draft_id, draft_setup["amal"])) as amal:
        amal.receive_json()
        amal.send_json(save(1, "<p>Saved before the drop</p>"))
        amal.receive_json()
    # The connection dropped. A new connection is a new join: it gets the newest version.
    with client.websocket_connect(url(draft_id, draft_setup["bilal"])) as bilal:
        state = bilal.receive_json()
        assert state["type"] == "draft.state"
        assert state["version"] == 2
        assert state["body"] == "<p>Saved before the drop</p>"


def test_fr04_a_bad_message_gets_an_error_and_the_connection_stays_open(client, draft_setup):
    draft_id = draft_setup["draft"]["id"]
    with client.websocket_connect(url(draft_id, draft_setup["amal"])) as amal:
        amal.receive_json()

        amal.send_json({"type": "draft.delete"})
        assert amal.receive_json()["code"] == "invalid_message"

        amal.send_json(save(1, "<p>Still connected</p>"))
        assert amal.receive_json()["type"] == "draft.saved"


def test_fr04_saved_text_is_cleaned_before_anyone_receives_it(client, draft_setup):
    draft_id = draft_setup["draft"]["id"]
    with client.websocket_connect(url(draft_id, draft_setup["amal"])) as amal:
        amal.receive_json()
        amal.send_json(
            save(1, '<p>Hi <a href="javascript:alert(1)">x</a></p><script>alert(1)</script>')
        )
        body = amal.receive_json()["body"]
        assert "<script" not in body
        assert "javascript:" not in body


def test_fr04_more_than_2000_visible_characters_is_refused(client, draft_setup):
    draft_id = draft_setup["draft"]["id"]
    with client.websocket_connect(url(draft_id, draft_setup["amal"])) as amal:
        amal.receive_json()
        amal.send_json(save(1, "<p>" + "a" * 2001 + "</p>"))
        assert amal.receive_json()["code"] == "invalid_message"


def test_fr04_a_published_draft_is_read_only(client, auth_headers, draft_setup):
    draft_id = draft_setup["draft"]["id"]
    with client.websocket_connect(url(draft_id, draft_setup["amal"])) as amal:
        amal.receive_json()
        amal.send_json(save(1, "<p>Final text</p>"))
        amal.receive_json()

        published = client.post(
            f"{API}/drafts/{draft_id}/publish",
            json={"version": 2},
            headers=auth_headers(draft_setup["amal"]),
        )
        assert published.status_code == 201

        amal.send_json(save(2, "<p>Too late</p>"))
        assert amal.receive_json()["code"] == "read_only"
