import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";

import { apiFetch } from "../api.js";
import { clearToken, getToken } from "./session.js";

/** Shows who is logged in, with a Log out button. Sends logged-out visitors to the login page. */
export default function AccountBar() {
  const navigate = useNavigate();
  const [user, setUser] = useState(null);

  useEffect(() => {
    if (!getToken()) {
      navigate("/login");
      return;
    }
    apiFetch("/auth/me")
      .then(setUser)
      .catch(() => {
        clearToken();
        navigate("/login");
      });
  }, [navigate]);

  function handleLogout() {
    clearToken();
    navigate("/login");
  }

  if (!user) {
    return null;
  }

  return (
    <nav>
      <p>
        Logged in as <strong>{user.display_name}</strong> ({user.global_role}) |{" "}
        <Link to="/feed">Feed</Link>
        {" | "}
        <Link to="/communities">Communities</Link>
        {" | "}
        <Link to="/moderation">Moderation and appeals</Link> | <Link to="/drafts">Drafts</Link>
        {user.global_role === "admin" && (
          <>
            {" "}
            | <Link to="/official-requests">Official requests</Link>
          </>
        )}{" "}
        |{" "}
        <button type="button" onClick={handleLogout}>
          Log out
        </button>
      </p>
    </nav>
  );
}
