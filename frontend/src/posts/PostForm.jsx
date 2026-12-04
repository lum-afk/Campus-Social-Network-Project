import { useState } from "react";

import { apiFetch } from "../api.js";
import RichTextEditor from "./RichTextEditor.jsx";
import "./posts.css";

export default function PostForm({ onPublished, communities = [] }) {
  const [body, setBody] = useState("");
  const [count, setCount] = useState(0);
  const [audience, setAudience] = useState("university");
  const [communityId, setCommunityId] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [editorKey, setEditorKey] = useState(0);

  const requiresCommunity = audience !== "university";

  const availableCommunities =
    audience === "community-university"
      ? communities.filter((community) => community.visibility === "open")
      : communities;

  const selectedCommunity = availableCommunities.find(
    (community) => String(community.id) === communityId,
  );

  function handleEditorChange(html, characterCount) {
    setBody(html);
    setCount(characterCount);
  }

  async function handleSubmit(event) {
    event.preventDefault();

    if (submitting) return;

    setError("");
    setSuccess("");

    if (count < 1 || count > 2000) {
      setError("Post must contain between 1 and 2000 characters.");
      return;
    }

    if (requiresCommunity && !selectedCommunity) {
      setError("Please select an available community.");
      return;
    }

    setSubmitting(true);

    let post;

    try {
      post = await apiFetch("/posts", {
        method: "POST",
        body: {
          body,
          audience: audience === "community" ? "community" : "university",
          community_id: requiresCommunity ? selectedCommunity.id : null,
        },
      });
    } catch (err) {
      setError(err.message);
      return;
    } finally {
      setSubmitting(false);
    }

    setBody("");
    setCount(0);
    setAudience("university");
    setCommunityId("");
    setEditorKey((previous) => previous + 1);
    setSuccess("Your post has been published!");

    onPublished?.(post);
  }

  return (
    <form className="post-form" onSubmit={handleSubmit}>
      <h2>Create a post</h2>

      <RichTextEditor key={editorKey} onChange={handleEditorChange} />

      <div className="post-form-field">
        <label htmlFor="post-audience">Who can see this post?</label>

        <select
          id="post-audience"
          value={audience}
          disabled={submitting}
          onChange={(event) => {
            setAudience(event.target.value);
            setCommunityId("");
          }}
        >
          <option value="university">University-wide</option>

          <option value="community">Community only</option>

          <option value="community-university">University-wide from an open community</option>
        </select>
      </div>

      {requiresCommunity && (
        <div className="post-form-field">
          <label htmlFor="post-community">Select community</label>

          <select
            id="post-community"
            value={communityId}
            disabled={submitting}
            onChange={(event) => setCommunityId(event.target.value)}
            required
          >
            <option value="">Choose a community</option>

            {availableCommunities.map((community) => (
              <option key={community.id} value={community.id}>
                {community.name} ({community.visibility})
              </option>
            ))}
          </select>

          {availableCommunities.length === 0 && (
            <p>No eligible communities are currently available for selection.</p>
          )}
        </div>
      )}

      <p className="post-audience-description">
        {audience === "university" && "Visible to all verified university users."}

        {audience === "community" && "Visible only to approved members of the selected community."}

        {audience === "community-university" &&
          "Associated with an open community and visible to the entire university."}
      </p>

      {error && (
        <p className="post-error" role="alert">
          {error}
        </p>
      )}

      {success && (
        <p className="post-success" role="status">
          {success}
        </p>
      )}

      <button
        type="submit"
        className="post-primary-button"
        disabled={
          submitting || count < 1 || count > 2000 || (requiresCommunity && !selectedCommunity)
        }
      >
        {submitting ? "Publishing..." : "Publish post"}
      </button>
    </form>
  );
}
