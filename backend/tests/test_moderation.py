"""Tests for moderation request validation."""

import pytest
from pydantic import ValidationError

from app.moderation.schemas import DecisionCreate, ReportCreate


def test_report_post():
    report = ReportCreate(post_id=1, reason="Spam")
    assert report.post_id == 1
    assert report.comment_id is None


def test_report_comment():
    report = ReportCreate(comment_id=1, reason="Harassment")
    assert report.comment_id == 1


def test_report_requires_target():
    with pytest.raises(ValidationError):
        ReportCreate(reason="Spam")


def test_report_rejects_two_targets():
    with pytest.raises(ValidationError):
        ReportCreate(post_id=1, comment_id=2, reason="Spam")


@pytest.mark.parametrize("reason", ["", "   ", "x" * 501])
def test_report_rejects_invalid_reason(reason):
    with pytest.raises(ValidationError):
        ReportCreate(post_id=1, reason=reason)


def test_report_rejects_invalid_id():
    with pytest.raises(ValidationError):
        ReportCreate(post_id=-1, reason="Spam")


def test_decision_rejects_invalid_action():
    with pytest.raises(ValidationError):
        DecisionCreate(action="delete", reason="Spam")


def test_decision_requires_reason():
    with pytest.raises(ValidationError):
        DecisionCreate(action="hide", reason="   ")
