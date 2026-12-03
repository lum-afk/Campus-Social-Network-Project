import { useEffect, useState } from "react";
import { Link } from "react-router";

import { apiFetch } from "../api.js";
import AccountBar from "../auth/AccountBar.jsx";

/** Administrators approve or reject requests for official university status. */
export default function OfficialRequestsPage() {
  const [requests, setRequests] = useState([]);
  const [refreshCount, setRefreshCount] = useState(0);
  const [message, setMessage] = useState("");

  useEffect(() => {
    apiFetch("/official-requests")
      .then(setRequests)
      .catch((err) => setMessage(err.message));
  }, [refreshCount]);

  async function decide(request, status) {
    try {
      await apiFetch(`/official-requests/${request.id}`, { method: "PATCH", body: { status } });
      setMessage(`Request ${status}.`);
      setRefreshCount((count) => count + 1);
    } catch (err) {
      setMessage(err.message);
    }
  }

  return (
    <main>
      <AccountBar />
      <h1>Official status requests</h1>
      {message && <p role="status">{message}</p>}
      {requests.length === 0 && <p>No requests are waiting.</p>}
      <ul>
        {requests.map((request) => (
          <li key={request.id}>
            <Link to={`/communities/${request.community_id}`}>
              Community {request.community_id}
            </Link>
            : {request.reason}{" "}
            <button type="button" onClick={() => decide(request, "approved")}>
              Approve
            </button>{" "}
            <button type="button" onClick={() => decide(request, "rejected")}>
              Reject
            </button>
          </li>
        ))}
      </ul>
    </main>
  );
}
