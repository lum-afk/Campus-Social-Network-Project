import { useState } from "react";
import { apiFetch } from "../api.js";
import DiscussionSummary from "../ai/DiscussionSummary.jsx";
import ReportButton from "../moderation/ReportButton.jsx";
import RichTextEditor from "./RichTextEditor.jsx";
import "./posts.css";

export default function PostCard({ post, currentUser, onUpdated, onDeleted }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [draftBody, setDraftBody] = useState(post.body);
  const [draftCount, setDraftCount] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [comments, setComments] = useState([]);
  const [commentsOpen, setCommentsOpen] = useState(false);
  const [commentBody, setCommentBody] = useState("");
  const [commentError, setCommentError] = useState("");

  const isAuthor = currentUser?.id === post.author_id;

  function startEditing() {
    const document = new DOMParser().parseFromString(post.body, "text/html");

    setDraftBody(post.body);
    setDraftCount(Array.from(document.body.textContent.trim()).length);
    setError("");
    setMenuOpen(false);
    setEditing(true);
  }

  async function handleSave(event) {
    event.preventDefault();

    if (busy || draftCount < 1 || draftCount > 2000) return;

    setBusy(true);
    setError("");

    try {
      const updatedPost = await apiFetch(`/posts/${post.post_id}`, {
        method: "PATCH",
        body: {
          body: draftBody,
          audience: post.audience,
          community_id: post.community_id,
        },
      });

      onUpdated(updatedPost);
      setEditing(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete() {
    setMenuOpen(false);

    if (busy) return;

    const confirmed = window.confirm("Are you sure you want to delete this post?");

    if (!confirmed) return;

    setBusy(true);
    setError("");

    try {
      await apiFetch(`/posts/${post.post_id}`, {
        method: "DELETE",
      });

      onDeleted(post.post_id);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleLike() {
    if (busy) return;

    setBusy(true);
    setError("");

    try {
      const result = await apiFetch(`/posts/${post.post_id}/likes/me`, {
        method: post.liked_by_me ? "DELETE" : "PUT",
      });

      onUpdated({
        ...post,
        liked_by_me: result.liked,
        like_count: result.like_count,
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleToggleComments() {
    if (busy) return;

    if (commentsOpen) {
      setCommentsOpen(false);
      return;
    }

    setBusy(true);
    setCommentError("");

    try {
      const data = await apiFetch(`/posts/${post.post_id}/comments`);

      setComments(data);
      setCommentsOpen(true);

      onUpdated({
        ...post,
        comment_count: data.length,
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleCommentSubmit(event) {
    event.preventDefault();

    const body = commentBody.trim();
    const count = Array.from(body).length;

    if (busy) return;

    if (count < 1 || count > 500) {
      setCommentError("Comments must contain between 1 and 500 characters.");
      return;
    }

    setBusy(true);
    setCommentError("");

    try {
      const comment = await apiFetch(`/posts/${post.post_id}/comments`, {
        method: "POST",
        body: { body },
      });

      setComments((previous) => [...previous, comment]);
      setCommentBody("");

      onUpdated({
        ...post,
        comment_count: post.comment_count + 1,
      });
    } catch (err) {
      setCommentError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <article className="post-card">
      <div className="post-card-header">
        <div className="post-avatar">{post.author_name?.charAt(0).toUpperCase() || "S"}</div>

        <div>
          <h3>{post.author_name}</h3>

          <div className="post-meta">
            <span>
              {post.audience === "community"
                ? "Community only"
                : post.community_id !== null
                  ? "University-wide · Open community"
                  : "University-wide"}
            </span>

            <span> · </span>

            <time dateTime={post.created_at}>{new Date(post.created_at).toLocaleString()}</time>
          </div>
        </div>

        {isAuthor && !editing && (
          <div className="post-menu">
            <button
              type="button"
              className="post-menu-button"
              aria-label="Post options"
              aria-expanded={menuOpen}
              disabled={busy}
              onClick={() => setMenuOpen(!menuOpen)}
            >
              ⋯
            </button>

            {menuOpen && (
              <div className="post-menu-dropdown">
                <button type="button" onClick={startEditing}>
                  Edit post
                </button>

                <button type="button" className="post-delete-button" onClick={handleDelete}>
                  Delete post
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {editing ? (
        <form className="post-edit-form" onSubmit={handleSave}>
          <RichTextEditor
            initialContent={draftBody}
            onChange={(html, count) => {
              setDraftBody(html);
              setDraftCount(count);
            }}
          />

          <div className="post-edit-actions">
            <button
              type="button"
              className="post-secondary-button"
              disabled={busy}
              onClick={() => {
                setEditing(false);
                setError("");
              }}
            >
              Cancel
            </button>

            <button
              type="submit"
              className="post-primary-button"
              disabled={busy || draftCount < 1 || draftCount > 2000}
            >
              {busy ? "Saving..." : "Save changes"}
            </button>
          </div>
        </form>
      ) : (
        <div className="post-body" dangerouslySetInnerHTML={{ __html: post.body }} />
      )}

      {error && (
        <p className="post-error" role="alert">
          {error}
        </p>
      )}

      <div className="post-interactions">
        {currentUser?.is_verified && <ReportButton target="post" id={post.post_id} />}
        <button
          type="button"
          className={`post-interaction-button ${post.liked_by_me ? "liked" : ""}`}
          aria-pressed={post.liked_by_me}
          disabled={busy || editing}
          onClick={handleLike}
        >
          {post.liked_by_me ? "♥" : "♡"} {post.like_count}{" "}
          {post.like_count === 1 ? "like" : "likes"}
        </button>

        <button
          type="button"
          className="post-interaction-button"
          aria-expanded={commentsOpen}
          disabled={busy || editing}
          onClick={handleToggleComments}
        >
          {post.comment_count} {post.comment_count === 1 ? "comment" : "comments"}
        </button>
      </div>

      {currentUser?.is_verified && !editing && (
        <DiscussionSummary
          key={JSON.stringify([currentUser.id, post.post_id, post.body, post.comment_count])}
          postId={post.post_id}
        />
      )}

      {commentsOpen && !editing && (
        <section className="post-comments" aria-label="Comments">
          {comments.length === 0 && (
            <p className="post-no-comments">No comments yet. Be the first to comment!</p>
          )}

          {comments.map((comment) => (
            <div className="post-comment" key={comment.comment_id}>
              <strong>{comment.author_name}</strong>

              <p>{comment.body}</p>
              {currentUser?.is_verified && (
                <ReportButton target="comment" id={comment.comment_id} />
              )}

              <time dateTime={comment.created_at}>
                {new Date(comment.created_at).toLocaleString()}
              </time>
            </div>
          ))}

          <form className="post-comment-form" onSubmit={handleCommentSubmit}>
            <textarea
              aria-label="Write a comment"
              placeholder="Write a comment..."
              value={commentBody}
              disabled={busy}
              onChange={(event) => setCommentBody(event.target.value)}
              rows={3}
            />

            <div className="post-comment-actions">
              <span
                className={
                  Array.from(commentBody.trim()).length > 500 ? "post-error" : "post-comment-count"
                }
              >
                {Array.from(commentBody.trim()).length} / 500
              </span>

              <button
                type="submit"
                className="post-primary-button"
                disabled={
                  busy || !commentBody.trim() || Array.from(commentBody.trim()).length > 500
                }
              >
                {busy ? "Please wait..." : "Comment"}
              </button>
            </div>

            {commentError && (
              <p className="post-error" role="alert">
                {commentError}
              </p>
            )}
          </form>
        </section>
      )}
    </article>
  );
}
