import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";

import { apiFetch } from "../api.js";
import AccountBar from "../auth/AccountBar.jsx";
import "../posts/posts.css";
import "./drafts.css";

/** Lists the drafts of the communities you organize, and starts new ones. */
export default function DraftsPage() {
  const navigate = useNavigate();
  const [drafts, setDrafts] = useState([]);
  const [communities, setCommunities] = useState([]);
  const [communityId, setCommunityId] = useState("");
  const [title, setTitle] = useState("");
  const [error, setError] = useState("");

  // Load the list and the communities once, when the page opens.
  useEffect(() => {
    apiFetch("/drafts")
      .then(setDrafts)
      .catch((err) => setError(err.message));
    apiFetch("/drafts/communities")
      .then((data) => {
        setCommunities(data);
        if (data.length > 0) setCommunityId(String(data[0].id));
      })
      .catch((err) => setError(err.message));
  }, []);

  async function handleCreate(event) {
    event.preventDefault();
    setError("");
    try {
      const draft = await apiFetch("/drafts", {
        method: "POST",
        body: { community_id: Number(communityId), title },
      });
      navigate(`/drafts/${draft.id}`);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <main>
      <AccountBar />
      <h1>Announcement drafts</h1>
      <p>Write announcements together with the other organizers of your community.</p>

      {error && (
        <p className="post-error" role="alert">
          {error}
        </p>
      )}

      {communities.length === 0 ? (
        <p>You are not an organizer of any community yet, so you cannot start a draft.</p>
      ) : (
        <form className="post-form" onSubmit={handleCreate}>
          <h2>New draft</h2>
          <div className="post-form-field">
            <label htmlFor="draft-community">Community</label>
            <select
              id="draft-community"
              value={communityId}
              onChange={(event) => setCommunityId(event.target.value)}
            >
              {communities.map((community) => (
                <option key={community.id} value={community.id}>
                  {community.name}
                </option>
              ))}
            </select>
          </div>
          <div className="post-form-field">
            <label htmlFor="draft-title">Title</label>
            <input
              id="draft-title"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              maxLength={100}
              required
            />
          </div>
          <button className="post-primary-button" type="submit">
            Start draft
          </button>
        </form>
      )}

      <h2>Your drafts</h2>
      {drafts.length === 0 ? (
        <p>No drafts yet.</p>
      ) : (
        <ul className="draft-list">
          {drafts.map((draft) => (
            <li key={draft.id}>
              <Link to={`/drafts/${draft.id}`}>{draft.title}</Link>{" "}
              <span className="post-meta">
                version {draft.version} · {draft.status}
              </span>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
