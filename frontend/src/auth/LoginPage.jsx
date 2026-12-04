import { useState } from "react";
import { Link, useNavigate } from "react-router";

import { apiFetch } from "../api.js";
import { saveToken } from "./session.js";

/** Login form. Saves the token and opens the communities page. */
export default function LoginPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    try {
      const result = await apiFetch("/auth/login", { method: "POST", body: { email, password } });
      saveToken(result.access_token);
      navigate("/communities");
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <main>
      <h1>Log in to Sila</h1>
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
            Password{" "}
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </label>
        </p>
        {error && <p role="alert">{error}</p>}
        <button type="submit">Log in</button>
      </form>
      <p>
        New here? <Link to="/register">Create an account</Link>
      </p>
    </main>
  );
}
