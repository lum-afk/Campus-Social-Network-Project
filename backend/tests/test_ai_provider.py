"""Tests for AI provider response validation and failure handling."""

import json
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.error import HTTPError, URLError

import pytest
from fastapi import HTTPException

from app.ai import provider


@pytest.fixture
def opener(monkeypatch):
    config = SimpleNamespace(
        ai_enabled=True,
        llm_model="test-model",
        llm_base_url="http://localhost:1234/v1",
        llm_api_key="",
        llm_timeout_seconds=60,
    )
    monkeypatch.setattr(provider, "settings", config)
    mock = Mock()
    monkeypatch.setattr(provider, "build_opener", lambda *args: mock)
    return mock


def test_provider_valid_summary(opener):
    payload = {
        "choices": [
            {
                "message": {"content": " Library meeting agreed. "},
                "finish_reason": "stop",
            }
        ]
    }
    opener.open.return_value = BytesIO(json.dumps(payload).encode())
    assert provider.generate_summary("Library discussion") == "Library meeting agreed."


@pytest.mark.parametrize(
    "payload",
    [
        b"not json",
        b"{}",
        b'{"choices":[]}',
        b'{"choices":[{"message":{"content":""},"finish_reason":"stop"}]}',
        b'{"choices":[{"message":{"content":"Incomplete"},"finish_reason":"length"}]}',
        b"x" * 65537,
    ],
)
def test_provider_rejects_invalid_response(opener, payload):
    opener.open.return_value = BytesIO(payload)
    with pytest.raises(HTTPException) as exc:
        provider.generate_summary("Discussion")
    assert exc.value.status_code == 502


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (TimeoutError(), 504),
        (URLError("Connection refused"), 503),
        (URLError(TimeoutError()), 504),
        (HTTPError("http://localhost", 500, "Error", {}, None), 502),
    ],
)
def test_provider_failure_handling(opener, error, expected):
    opener.open.side_effect = error
    with pytest.raises(HTTPException) as exc:
        provider.generate_summary("Discussion")
    assert exc.value.status_code == expected


def test_provider_disabled(opener, monkeypatch):
    monkeypatch.setattr(provider.settings, "ai_enabled", False)
    with pytest.raises(HTTPException) as exc:
        provider.generate_summary("Discussion")
    assert exc.value.status_code == 503
    opener.open.assert_not_called()
