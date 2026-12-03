import { useState } from "react";
import { Link } from "react-router";

import { apiFetch } from "../api.js";

/** Sign-up form. After success it shows the mock verification email. */
export default function RegisterPage() {
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [verificationToken, setVerificationToken] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSaving(true);
    try {
      const account = await apiFetch("/auth/register", {
        method: "POST",
        body: { email, display_name: displayName, password },
      });
      setVerificationToken(account.verification_token);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  if (verificationToken) {
    return (
      <main>
        <h1>Check your email</h1>
        <p>
          Mock email: this project does not send real emails, so your verification link is shown
          here.
        </p>
        <p>
          <Link to={`/verify?token=${encodeURIComponent(verificationToken)}`}>
            Verify my account
          </Link>
        </p>
      </main>
    );
  }

  return (
    <main>
      <h1>Create your Sila account</h1>
      <form onSubmit={handleSubmit}>
        <p>
          <label>
            University email{" "}
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </label>
        </p>
        <p>
          <label>
            Display name{" "}
            <input
              value={displayName}
              onChange={(event) => setDisplayName(event.target.value)}
              maxLength={50}
              required
            />
          </label>
        </p>
        <p>
          <label>
            Password (8 to 64 characters){" "}
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              minLength={8}
              maxLength={64}
              required
            />
          </label>
        </p>
        {error && <p role="alert">{error}</p>}
        <button type="submit" disabled={saving}>
          {saving ? "Creating..." : "Create account"}
        </button>
      </form>
      <p>
        Already have an account? <Link to="/login">Log in</Link>
      </p>
    </main>
  );
}
