import { useState } from "react";
import { Link, useSearchParams } from "react-router";

import { apiFetch } from "../api.js";

/** Confirms an account with the token from the (mock) verification email. */
export default function VerifyPage() {
  const [searchParams] = useSearchParams();
  const [token, setToken] = useState(searchParams.get("token") ?? "");
  const [error, setError] = useState("");
  const [verified, setVerified] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    try {
      await apiFetch("/auth/verify", { method: "POST", body: { token } });
      setVerified(true);
    } catch (err) {
      setError(err.message);
    }
  }

  if (verified) {
    return (
      <main>
        <h1>Email verified</h1>
        <p>
          Your account is ready. <Link to="/login">Log in</Link>
        </p>
      </main>
    );
  }

  return (
    <main>
      <h1>Verify your email</h1>
      <form onSubmit={handleSubmit}>
        <p>
          <label>
            Verification code{" "}
            <input value={token} onChange={(event) => setToken(event.target.value)} required />
          </label>
        </p>
        {error && <p role="alert">{error}</p>}
        <button type="submit">Verify my account</button>
      </form>
    </main>
  );
}
