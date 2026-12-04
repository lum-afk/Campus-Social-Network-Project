"""Tests for post validation, creation and audience control."""

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.communities.models import Visibility
from app.communities.schemas import CommunityCreate
from app.communities.service import create_community, join_community
from app.posts.models import Audience, ContentStatus, Like, Post
from app.posts.schemas import CommentCreate, PostCreate, PostUpdate
from app.posts.service import (
    can_view_post,
    create_comment,
    create_post,
    delete_post,
    get_visible_post,
    like_post,
    list_comments,
    list_posts,
    unlike_post,
    update_post,
    validate_post_body,
    visible_text,
)


def test_fr03_html_tags_are_not_counted():
    """Only visible text counts towards the limit."""
    assert visible_text("<p><strong>Hello</strong></p>") == "Hello"


def test_fr03_html_entities_are_decoded():
    """An HTML entity counts as its decoded character."""
    assert visible_text("<p>A &amp; B</p>") == "A & B"


def test_fr03_empty_post_is_rejected():
    """A post containing no visible text is rejected."""
    with pytest.raises(HTTPException) as error:
        validate_post_body("<p> </p>")

    assert error.value.status_code == 422


def test_fr03_maximum_length_is_accepted():
    """Exactly 2000 visible characters are allowed."""
    body = "<p>" + "a" * 2000 + "</p>"
    assert validate_post_body(body) == body


def test_fr03_over_limit_post_is_rejected():
    """A post with 2001 visible characters is rejected."""
    body = "<p>" + "a" * 2001 + "</p>"

    with pytest.raises(HTTPException) as error:
        validate_post_body(body)

    assert error.value.status_code == 422


def test_fr03_create_post_sanitizes_html(session, make_user):
    """Only cleaned HTML is saved in the database."""
    user = make_user()

    post = create_post(
        session,
        user,
        PostCreate(body="<p>Hello</p><script>alert(1)</script>"),
    )

    saved = session.get(Post, post.id)

    assert saved.body == "<p>Hello</p>"
    assert saved.author_id == user.id


def test_fr03_unverified_user_cannot_publish(session, make_user):
    """Unverified users cannot create posts."""
    user = make_user(verified=False)

    with pytest.raises(HTTPException) as error:
        create_post(
            session,
            user,
            PostCreate(body="<p>Hello</p>"),
        )

    assert error.value.status_code == 403


def test_fr03_author_id_cannot_be_supplied():
    """The client cannot impersonate another author."""
    with pytest.raises(ValidationError):
        PostCreate(
            body="<p>Hello</p>",
            author_id=999,
        )


def test_fr05_invalid_audience_is_rejected():
    """Only recognized audience options are accepted."""
    with pytest.raises(ValidationError):
        PostCreate(
            body="<p>Hello</p>",
            audience="everyone",
        )


def test_fr05_university_post_is_visible(session, make_user):
    """Verified students can view university-wide posts."""
    author = make_user()
    viewer = make_user()

    post = create_post(
        session,
        author,
        PostCreate(body="<p>Hello</p>"),
    )

    assert can_view_post(session, viewer, post) is True


def test_fr05_unverified_user_cannot_view(session, make_user):
    """Unverified users cannot view posts."""
    author = make_user()
    viewer = make_user(verified=False)

    post = create_post(
        session,
        author,
        PostCreate(body="<p>Hello</p>"),
    )

    assert can_view_post(session, viewer, post) is False


def test_fr05_community_audience_requires_community(session, make_user):
    """Community-only posts must identify a community."""
    user = make_user()

    with pytest.raises(HTTPException) as error:
        create_post(
            session,
            user,
            PostCreate(
                body="<p>Hello</p>",
                audience=Audience.COMMUNITY,
            ),
        )

    assert error.value.status_code == 422


def test_fr05_outsider_cannot_read_community_post(session, make_user):
    """Only approved members can view restricted posts."""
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
            body="<p>Private announcement</p>",
            audience=Audience.COMMUNITY,
            community_id=community.id,
        ),
    )

    assert can_view_post(session, author, post) is True
    assert can_view_post(session, outsider, post) is False


def test_fr05_pending_member_cannot_view_post(session, make_user):
    """Pending membership does not grant access."""
    author = make_user()
    viewer = make_user()

    community = create_community(
        session,
        author,
        CommunityCreate(
            name="Restricted Club",
            visibility=Visibility.RESTRICTED,
        ),
    )

    join_community(session, viewer, community)

    post = create_post(
        session,
        author,
        PostCreate(
            body="<p>Private announcement</p>",
            audience=Audience.COMMUNITY,
            community_id=community.id,
        ),
    )

    assert can_view_post(session, viewer, post) is False


def test_fr05_restricted_post_cannot_be_university_wide(session, make_user):
    """Restricted community content must remain private."""
    user = make_user()

    community = create_community(
        session,
        user,
        CommunityCreate(
            name="Private Group",
            visibility=Visibility.RESTRICTED,
        ),
    )

    with pytest.raises(HTTPException) as error:
        create_post(
            session,
            user,
            PostCreate(
                body="<p>Private content</p>",
                audience=Audience.UNIVERSITY,
                community_id=community.id,
            ),
        )

    assert error.value.status_code == 422


@pytest.mark.parametrize(
    "status",
    [ContentStatus.HIDDEN, ContentStatus.DELETED],
)
def test_fr05_unavailable_content_cannot_be_viewed(session, make_user, status):
    """Hidden and deleted posts are not normally visible."""
    user = make_user()

    post = create_post(
        session,
        user,
        PostCreate(body="<p>Hello</p>"),
    )

    post.status = status
    session.add(post)
    session.commit()

    assert can_view_post(session, user, post) is False


def test_fr05_missing_post_returns_404(session, make_user):
    """A nonexistent post returns a 404 error."""
    user = make_user()

    with pytest.raises(HTTPException) as error:
        get_visible_post(session, user, 99999)

    assert error.value.status_code == 404


def test_fr03_post_creation_can_be_rolled_back(session, make_user):
    """Draft publication can share a database transaction."""
    user = make_user()

    post = create_post(
        session,
        user,
        PostCreate(body="<p>Announcement</p>"),
        commit=False,
    )

    post_id = post.id
    assert post_id is not None

    session.rollback()

    assert session.get(Post, post_id) is None


def test_fr05_approved_member_can_view_restricted_post(session, make_user):
    """Approved members can view restricted community posts."""
    from app.communities.service import approve_membership

    author = make_user()
    viewer = make_user()

    community = create_community(
        session,
        author,
        CommunityCreate(
            name="Private Club",
            visibility=Visibility.RESTRICTED,
        ),
    )

    membership = join_community(session, viewer, community)
    approve_membership(session, membership)

    post = create_post(
        session,
        author,
        PostCreate(
            body="<p>Private announcement</p>",
            audience=Audience.COMMUNITY,
            community_id=community.id,
        ),
    )

    assert can_view_post(session, viewer, post) is True


def test_fr05_outsider_cannot_publish_in_community(session, make_user):
    """Nonmembers cannot publish community posts."""
    organizer = make_user()
    outsider = make_user()

    community = create_community(
        session,
        organizer,
        CommunityCreate(
            name="Private Club",
            visibility=Visibility.RESTRICTED,
        ),
    )

    with pytest.raises(HTTPException) as error:
        create_post(
            session,
            outsider,
            PostCreate(
                body="<p>Hello</p>",
                audience=Audience.COMMUNITY,
                community_id=community.id,
            ),
        )

    assert error.value.status_code == 403


def test_fr05_private_post_returns_404_to_outsider(session, make_user):
    """Outsiders cannot discover private posts by ID."""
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
            body="<p>Private announcement</p>",
            audience=Audience.COMMUNITY,
            community_id=community.id,
        ),
    )

    with pytest.raises(HTTPException) as error:
        get_visible_post(session, outsider, post.id)

    assert error.value.status_code == 404


def test_fr05_open_community_university_post_is_visible(session, make_user):
    """University-wide posts in open communities are visible."""
    author = make_user()
    viewer = make_user()

    community = create_community(
        session,
        author,
        CommunityCreate(
            name="Open Club",
            visibility=Visibility.OPEN,
        ),
    )

    post = create_post(
        session,
        author,
        PostCreate(
            body="<p>Public announcement</p>",
            audience=Audience.UNIVERSITY,
            community_id=community.id,
        ),
    )

    assert can_view_post(session, viewer, post) is True


def test_fr05_nonexistent_community_is_rejected(session, make_user):
    """Posts cannot reference nonexistent communities."""
    user = make_user()

    with pytest.raises(HTTPException) as error:
        create_post(
            session,
            user,
            PostCreate(
                body="<p>Hello</p>",
                audience=Audience.COMMUNITY,
                community_id=99999,
            ),
        )

    assert error.value.status_code == 404


def test_fr03_feed_shows_published_posts(session, make_user):
    """Published posts appear in the feed, newest first."""
    user = make_user()

    first = create_post(session, user, PostCreate(body="<p>First post</p>"))
    second = create_post(session, user, PostCreate(body="<p>Second post</p>"))

    posts = list_posts(session, user)

    assert [post.id for post in posts] == [second.id, first.id]


def test_fr05_feed_excludes_private_posts(session, make_user):
    """Private posts do not appear in an outsider's feed."""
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

    create_post(
        session,
        author,
        PostCreate(
            body="<p>Private announcement</p>",
            audience=Audience.COMMUNITY,
            community_id=community.id,
        ),
    )

    assert list_posts(session, outsider) == []


def test_fr03_author_can_edit_post(session, make_user):
    """The author can update their own post."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Original</p>"))

    updated = update_post(
        session,
        user,
        post.id,
        PostUpdate(body="<p>Updated</p>"),
    )

    assert updated.body == "<p>Updated</p>"


def test_fr03_non_author_cannot_edit_post(session, make_user):
    """Other students cannot edit someone else's post."""
    author = make_user()
    outsider = make_user()

    post = create_post(session, author, PostCreate(body="<p>Hello</p>"))

    with pytest.raises(HTTPException) as error:
        update_post(
            session,
            outsider,
            post.id,
            PostUpdate(body="<p>Changed</p>"),
        )

    assert error.value.status_code == 403
    assert post.body == "<p>Hello</p>"


def test_fr03_edited_post_is_sanitized(session, make_user):
    """Edited HTML must also be sanitized."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    updated = update_post(
        session,
        user,
        post.id,
        PostUpdate(body="<p>Updated</p><script>alert(1)</script>"),
    )

    assert updated.body == "<p>Updated</p>"


def test_fr03_invalid_edit_is_rejected(session, make_user):
    """An empty edit must not replace the existing post."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Original</p>"))

    with pytest.raises(HTTPException) as error:
        update_post(
            session,
            user,
            post.id,
            PostUpdate(body="<p> </p>"),
        )

    assert error.value.status_code == 422
    assert post.body == "<p>Original</p>"


def test_fr03_author_can_delete_post(session, make_user):
    """Deleting a post changes its status and hides it."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    delete_post(session, user, post.id)

    saved_post = session.get(Post, post.id)

    assert saved_post.status == ContentStatus.DELETED
    assert list_posts(session, user) == []


def test_fr03_non_author_cannot_delete_post(session, make_user):
    """Only the author can delete their post."""
    author = make_user()
    outsider = make_user()

    post = create_post(session, author, PostCreate(body="<p>Hello</p>"))

    with pytest.raises(HTTPException) as error:
        delete_post(session, outsider, post.id)

    assert error.value.status_code == 403
    assert post.status == ContentStatus.PUBLISHED


def test_fr06_user_can_like_post(session, make_user):
    """A student can like a visible post."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    like_post(session, user, post.id)

    assert session.get(Like, (user.id, post.id)) is not None


def test_fr06_repeated_like_is_safe(session, make_user):
    """Repeated likes do not create duplicate records."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    like_post(session, user, post.id)
    like_post(session, user, post.id)

    assert session.get(Like, (user.id, post.id)) is not None


def test_fr06_user_can_unlike_post(session, make_user):
    """Unliking removes the user's like."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    like_post(session, user, post.id)
    unlike_post(session, user, post.id)

    assert session.get(Like, (user.id, post.id)) is None


def test_fr06_user_can_create_comment(session, make_user):
    """A valid comment is saved under the correct post."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    comment = create_comment(
        session,
        user,
        post.id,
        CommentCreate(body="Nice post!"),
    )

    assert comment.body == "Nice post!"
    assert comment.author_id == user.id
    assert comment.post_id == post.id


def test_fr06_empty_comment_is_rejected(session, make_user):
    """Whitespace-only comments are not allowed."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    with pytest.raises(HTTPException) as error:
        create_comment(
            session,
            user,
            post.id,
            CommentCreate(body="   "),
        )

    assert error.value.status_code == 422


def test_fr06_maximum_comment_length_is_allowed(session, make_user):
    """A comment containing 500 characters is accepted."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    comment = create_comment(
        session,
        user,
        post.id,
        CommentCreate(body="a" * 500),
    )

    assert len(comment.body) == 500


def test_fr06_long_comment_is_rejected(session, make_user):
    """Comments containing 501 characters are rejected."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    with pytest.raises(HTTPException) as error:
        create_comment(
            session,
            user,
            post.id,
            CommentCreate(body="a" * 501),
        )

    assert error.value.status_code == 422


def test_fr06_hidden_comments_are_excluded(session, make_user):
    """Hidden comments do not appear in normal discussions."""
    user = make_user()

    post = create_post(session, user, PostCreate(body="<p>Hello</p>"))

    visible = create_comment(
        session,
        user,
        post.id,
        CommentCreate(body="Visible comment"),
    )

    hidden = create_comment(
        session,
        user,
        post.id,
        CommentCreate(body="Hidden comment"),
    )

    hidden.status = ContentStatus.HIDDEN
    session.add(hidden)
    session.commit()

    comments = list_comments(session, user, post.id)

    assert [comment.id for comment in comments] == [visible.id]


def test_fr06_outsider_cannot_interact_with_private_post(session, make_user):
    """Outsiders cannot like, comment on or read private discussions."""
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
            body="<p>Private announcement</p>",
            audience=Audience.COMMUNITY,
            community_id=community.id,
        ),
    )

    with pytest.raises(HTTPException) as error:
        like_post(session, outsider, post.id)

    assert error.value.status_code == 404

    with pytest.raises(HTTPException) as error:
        create_comment(
            session,
            outsider,
            post.id,
            CommentCreate(body="Hello"),
        )

    assert error.value.status_code == 404

    with pytest.raises(HTTPException) as error:
        list_comments(session, outsider, post.id)

    assert error.value.status_code == 404
