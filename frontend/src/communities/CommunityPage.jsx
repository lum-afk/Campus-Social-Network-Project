import { useEffect, useState } from "react";
import { useParams } from "react-router";

import { apiFetch } from "../api.js";
import AccountBar from "../auth/AccountBar.jsx";

/** One community. Organizers also see join requests and can ask for official status. */
export default function CommunityPage() {
  const { communityId } = useParams();
  const [community, setCommunity] = useState(null);
  const [memberships, setMemberships] = useState(null);
  const [refreshCount, setRefreshCount] = useState(0);
  const [message, setMessage] = useState("");
  const [reason, setReason] = useState("");

  useEffect(() => {
    apiFetch(`/communities/${communityId}`)
      .then(setCommunity)
      .catch((err) => setMessage(err.message));
    // The backend decides: this list only loads for organizers (others get 403).
    apiFetch(`/communities/${communityId}/memberships`)
      .then(setMemberships)
      .catch(() => setMemberships(null));
  }, [communityId, refreshCount]);

  async function approve(member) {
    try {
      await apiFetch(`/communities/${communityId}/memberships/${member.user_id}`, {
        method: "PATCH",
        body: { status: "approved" },
      });
      setMessage(`${member.display_name} is now a member.`);
      setRefreshCount((count) => count + 1);
    } catch (err) {
      setMessage(err.message);
    }
  }

  async function reject(member) {
    try {
      await apiFetch(`/communities/${communityId}/memberships/${member.user_id}`, {
        method: "DELETE",
      });
      setMessage(`Request from ${member.display_name} rejected.`);
      setRefreshCount((count) => count + 1);
    } catch (err) {
      setMessage(err.message);
    }
  }

  async function requestOfficial(event) {
    event.preventDefault();
    try {
      await apiFetch(`/communities/${communityId}/official-requests`, {
        method: "POST",
        body: { reason },
      });
      setMessage("Request sent. An administrator will decide.");
      setReason("");
    } catch (err) {
      setMessage(err.message);
    }
  }

  return (
    <main>
      <AccountBar />
      {message && <p role="status">{message}</p>}
      {community && (
        <>
          <h1>{community.name}</h1>
          <p>{community.description}</p>
          <p>
            {community.visibility === "open"
              ? "Open: anyone can join at once."
              : "Restricted: an organizer approves new members."}{" "}
            {community.is_official && "Official university community."}
          </p>
        </>
      )}

      {memberships && (
        <section>
          <h2>Members and join requests (organizers only)</h2>
          <ul>
            {memberships.map((member) => (
              <li key={member.user_id}>
                {member.display_name}: {member.role}, {member.status}
                {member.status === "pending" && (
                  <>
                    {" "}
                    <button type="button" onClick={() => approve(member)}>
                      Approve
                    </button>{" "}
                    <button type="button" onClick={() => reject(member)}>
                      Reject
                    </button>
                  </>
                )}
              </li>
            ))}
          </ul>

          {community && !community.is_official && (
            <form onSubmit={requestOfficial}>
              <h2>Request official university status</h2>
              <p>
                <label>
                  Reason{" "}
                  <input
                    value={reason}
                    onChange={(event) => setReason(event.target.value)}
                    maxLength={500}
                    required
                  />
                </label>
              </p>
              <button type="submit">Send request</button>
            </form>
          )}
        </section>
      )}
    </main>
  );
}
