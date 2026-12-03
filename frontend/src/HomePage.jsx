import { useEffect, useState } from "react";

import { apiFetch } from "./api.js";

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
    </main>
  );
}
