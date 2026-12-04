import { useEffect, useState } from "react";
import { Link } from "react-router";

import { apiFetch } from "../api.js";
import AccountBar from "../auth/AccountBar.jsx";

/** Lists every community, with a form to create one and a button to join each one. */
export default function CommunitiesPage() {
  const [communities, setCommunities] = useState([]);
  const [refreshCount, setRefreshCount] = useState(0);
  const [message, setMessage] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [visibility, setVisibility] = useState("open");

  useEffect(() => {
    apiFetch("/communities")
      .then(setCommunities)
      .catch((err) => setMessage(err.message));
  }, [refreshCount]);

  async function handleCreate(event) {
    event.preventDefault();
    try {
      const community = await apiFetch("/communities", {
        method: "POST",
        body: { name, description, visibility },
      });
      setMessage(`Created ${community.name}. You are its organizer.`);
      setName("");
      setDescription("");
      setRefreshCount((count) => count + 1);
    } catch (err) {
      setMessage(err.message);
    }
  }

  async function handleJoin(community) {
    try {
      const membership = await apiFetch(`/communities/${community.id}/memberships`, {
        method: "POST",
      });
      if (membership.status === "approved") {
        setMessage(`You joined ${community.name}.`);
      } else {
        setMessage(`Request sent to ${community.name}. An organizer must approve it.`);
      }
    } catch (err) {
      setMessage(err.message);
    }
  }

  return (
    <main>
      <AccountBar />
      <h1>Communities</h1>
      {message && <p role="status">{message}</p>}

      <ul>
        {communities.map((community) => (
          <li key={community.id}>
            <Link to={`/communities/${community.id}`}>{community.name}</Link> (
            {community.visibility}
            {community.is_official && ", official"}) {community.description}{" "}
            <button type="button" onClick={() => handleJoin(community)}>
              Join
            </button>
          </li>
        ))}
      </ul>

      <h2>Create a community</h2>
      <form onSubmit={handleCreate}>
        <p>
          <label>
            Name{" "}
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              minLength={3}
              maxLength={60}
              required
            />
          </label>
        </p>
        <p>
          <label>
            Description{" "}
            <input
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              maxLength={500}
            />
          </label>
        </p>
        <p>
          <label>
            Who can join{" "}
            <select value={visibility} onChange={(event) => setVisibility(event.target.value)}>
              <option value="open">Open: anyone joins at once</option>
              <option value="restricted">Restricted: an organizer approves</option>
            </select>
          </label>
        </p>
        <button type="submit">Create community</button>
      </form>
    </main>
  );
}
