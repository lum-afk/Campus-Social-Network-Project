"""Tests for post, comment and like database models."""

import pytest
from sqlalchemy.exc import IntegrityError

from app.posts.models import Audience, Comment, ContentStatus, Like, Post


def test_fr03_post_can_be_saved(session, make_user):
    """A post can be stored and retrieved from the database."""
    user = make_user()

    post = Post(
        author_id=user.id,
        body="<p>Hello everyone!</p>",
    )

    session.add(post)
    session.commit()
    session.refresh(post)

    saved_post = session.get(Post, post.id)

    assert saved_post.body == "<p>Hello everyone!</p>"
    assert saved_post.author_id == user.id
    assert saved_post.audience == Audience.UNIVERSITY
    assert saved_post.status == ContentStatus.PUBLISHED


def test_fr06_comment_can_be_saved(session, make_user):
    """A comment can be linked to an existing post."""
    user = make_user()
    post = Post(author_id=user.id, body="<p>Hello</p>")

    session.add(post)
    session.commit()
    session.refresh(post)

    comment = Comment(
        post_id=post.id,
        author_id=user.id,
        body="Nice post!",
    )

    session.add(comment)
    session.commit()
    session.refresh(comment)

    saved_comment = session.get(Comment, comment.id)

    assert saved_comment.body == "Nice post!"
    assert saved_comment.post_id == post.id


def test_fr06_like_can_be_saved(session, make_user):
    """A user can like an existing post."""
    user = make_user()
    post = Post(author_id=user.id, body="<p>Hello</p>")

    session.add(post)
    session.commit()
    session.refresh(post)

    like = Like(user_id=user.id, post_id=post.id)

    session.add(like)
    session.commit()

    assert session.get(Like, (user.id, post.id)) is not None


def test_fr06_duplicate_like_is_rejected(session, make_user):
    """A user cannot like the same post twice."""
    user = make_user()
    post = Post(author_id=user.id, body="<p>Hello</p>")

    session.add(post)
    session.commit()
    session.refresh(post)

    session.add(Like(user_id=user.id, post_id=post.id))
    session.commit()

    session.add(Like(user_id=user.id, post_id=post.id))

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_fr06_comment_requires_existing_post(session, make_user):
    """A comment cannot reference a nonexistent post."""
    user = make_user()

    comment = Comment(
        post_id=99999,
        author_id=user.id,
        body="Hello",
    )

    session.add(comment)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()


def test_fr03_post_requires_existing_author(session):
    """A post cannot reference a nonexistent user."""
    post = Post(
        author_id=99999,
        body="<p>Hello</p>",
    )

    session.add(post)

    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()
