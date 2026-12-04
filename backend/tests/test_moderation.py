"""Tests for moderation request validation."""

import pytest
from pydantic import ValidationError

from app.moderation.schemas import (
    AppealCreate,
    AppealReviewCreate,
    DecisionCreate,
    ReportCreate,
)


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


def test_appeal_valid():
    appeal = AppealCreate(
        decision_id=1,
        reason="My post did not violate the rules.",
    )
    assert appeal.decision_id == 1


def test_appeal_invalid_decision():
    with pytest.raises(ValidationError):
        AppealCreate(decision_id=0, reason="Review")


@pytest.mark.parametrize("reason", ["", "   ", "x" * 501])
def test_appeal_invalid_reason(reason):
    with pytest.raises(ValidationError):
        AppealCreate(decision_id=1, reason=reason)


@pytest.mark.parametrize("outcome", ["upheld", "overturned", "escalated"])
def test_appeal_review_valid(outcome):
    review = AppealReviewCreate(
        outcome=outcome,
        reason="Evidence reviewed.",
    )
    assert review.outcome == outcome


@pytest.mark.parametrize("outcome", ["pending", "delete"])
def test_appeal_review_invalid_outcome(outcome):
    with pytest.raises(ValidationError):
        AppealReviewCreate(
            outcome=outcome,
            reason="Review",
        )


def test_appeal_review_requires_reason():
    with pytest.raises(ValidationError):
        AppealReviewCreate(
            outcome="upheld",
            reason="   ",
        )
