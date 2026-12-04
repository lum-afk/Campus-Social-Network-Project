import { useEffect, useState } from "react";

import { apiFetch } from "./api.js";
import { Link } from "react-router";
import "./posts/posts.css";

/** Start page: shows whether the backend and database are reachable. */
export default function HomePage() {
  const [backendStatus, setBackendStatus] = useState("checking…");

  // Ask the backend once, after the first render (empty dependency list).
  useEffect(() => {
    apiFetch("/health")
      .then((data) => setBackendStatus(data.status))
      .catch((error) => setBackendStatus(`unreachable (${error.message})`));
  }, []);

  return (
    <main>
      <h1>Sila</h1>
      <p>Private social network for our university.</p>
      <p>Backend: {backendStatus}</p>
      <nav className="feed-nav">
        <Link to="/feed">Campus Feed</Link>
        <Link to="/communities">Communities</Link>
        <Link to="/login">Log in</Link>
        <Link to="/register">Register</Link>
      </nav>
    </main>
  );
}
