"""Tests for the demonstration data script (scripts/seed.py).

The seed runs on the same fresh temporary database as every test, then the demo
accounts are used through the real API, the way the oral-exam demo will use them.
"""

import pytest

from scripts.seed import DEMO_PASSWORD, email_of, seed

API = "/api/v1"


@pytest.fixture
def demo(session):
    return seed(session)


def login(client, key):
    response = client.post(
        f"{API}/auth/login", json={"email": email_of(key), "password": DEMO_PASSWORD}
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_seed_accounts_log_in_and_have_the_right_roles(client, demo):
    roles = {
        key: client.get(f"{API}/auth/me", headers=login(client, key)).json()["global_role"]
        for key in ("amal", "mona", "majid", "ada")
    }
    assert roles == {"amal": "student", "mona": "moderator", "majid": "moderator", "ada": "admin"}


def test_seed_stores_passwords_only_as_hashes(demo):
    assert all(user.password_hash != DEMO_PASSWORD for user in demo.values())
    assert all(user.password_hash.startswith("$2") for user in demo.values())  # bcrypt


def test_seed_refuses_a_database_that_already_has_data(session, demo):
    with pytest.raises(RuntimeError):
        seed(session)


def test_seed_two_organizers_can_open_the_shared_draft(client, demo):
    for key in ("amal", "bilal"):
        drafts = client.get(f"{API}/drafts", headers=login(client, key)).json()
        assert [d["title"] for d in drafts] == ["Spring robotics fair"]
    # Chen is a member, not an organizer.
    assert client.get(f"{API}/drafts", headers=login(client, "chen")).json() == []


def test_seed_moderator_has_a_pending_report_to_review(client, demo):
    reports = client.get(f"{API}/moderation/reports", headers=login(client, "mona")).json()
    assert [r["status"] for r in reports] == ["pending"]


def test_seed_admin_has_an_official_request_to_decide(client, demo):
    requests = client.get(f"{API}/official-requests", headers=login(client, "ada")).json()
    assert len(requests) == 1


def test_seed_restricted_community_post_stays_private(client, demo):
    chen_feed = client.get(f"{API}/posts", headers=login(client, "chen")).json()
    amal_feed = client.get(f"{API}/posts", headers=login(client, "amal")).json()
    # Chen's Chess Society membership is still pending; Amal is an approved member.
    assert not any("tournament" in post["body"] for post in chen_feed)
    assert any("tournament" in post["body"] for post in amal_feed)
