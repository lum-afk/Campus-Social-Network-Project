import { useEffect, useState } from "react";
import { apiFetch } from "../api.js";
import AccountBar from "../auth/AccountBar.jsx";
import ReasonForm from "./ReasonForm.jsx";
import "./moderation.css";

const root = "/moderation";
const reviewActions = [
  { value: "upheld", label: "Uphold" },
  { value: "overturned", label: "Overturn" },
];

async function loadData() {
  const user = await apiFetch("/auth/me");
  const moderator = user.global_role === "moderator" && user.is_verified;
  const [decisions, appeals, reports] = await Promise.all([
    apiFetch(`${root}/decisions/mine`),
    apiFetch(`${root}/appeals`),
    moderator ? apiFetch(`${root}/reports?status=pending`) : Promise.resolve([]),
  ]);
  return { user, decisions, appeals, reports };
}

export default function ModerationPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    loadData()
      .then((result) => {
        if (active) setData(result);
      })
      .catch((err) => {
        if (active) setError(err.message);
      });
    return () => {
      active = false;
    };
  }, []);
  async function mutate(path, method, body) {
    await apiFetch(root + path, { method, body });
    try {
      setData(await loadData());
    } catch (err) {
      setError(`Saved, but refresh failed: ${err.message}`);
    }
  }
  const user = data?.user;
  const moderator = user?.is_verified && user.global_role === "moderator";
  const admin = user?.is_verified && user.global_role === "admin";
  return (
    <main className="moderation-page">
      <AccountBar />
      <h1>Moderation and appeals</h1>
      {error && <p role="alert">{error}</p>}
      {!data && !error && <p>Loading…</p>}
      {data && (
        <>
          <h2>My moderation decisions</h2>
          {!data.decisions.length && <p>No hiding decisions.</p>}
          {data.decisions.map((decision) => {
            const appeal = data.appeals.find((item) => item.decision_id === decision.id);
            return (
              <article key={decision.id}>
                <h3>Decision #{decision.id}</h3>
                <p>
                  {decision.action}: {decision.reason}
                </p>
                <p>{decision.created_at}</p>
                {appeal ? (
                  <p>Appeal status: {appeal.status}</p>
                ) : (
                  user.is_verified && (
                    <ReasonForm
                      label="Appeal reason (within seven days)"
                      actions={[{ value: "appeal", label: "Submit appeal" }]}
                      onSubmit={(_, reason) =>
                        mutate("/appeals", "POST", { decision_id: decision.id, reason })
                      }
                    />
                  )
                )}
              </article>
            );
          })}
          {moderator && (
            <>
              <h2>Pending reports</h2>
              {!data.reports.length && <p>No pending reports.</p>}
              {data.reports.map((report) => (
                <article key={report.id}>
                  <h3>Report #{report.id}</h3>
                  <p>
                    {report.post_id ? `Post #${report.post_id}` : `Comment #${report.comment_id}`}
                  </p>
                  <p>{report.reason}</p>
                  <ReasonForm
                    label="Decision reason"
                    actions={[
                      { value: "dismiss", label: "Dismiss" },
                      { value: "hide", label: "Hide content" },
                    ]}
                    onSubmit={(action, reason) =>
                      mutate(`/reports/${report.id}/decision`, "POST", { action, reason })
                    }
                  />
                </article>
              ))}
            </>
          )}
          <h2>{moderator || admin ? "Appeal queue and my appeals" : "My appeals"}</h2>
          {!data.appeals.length && <p>No appeals.</p>}
          {data.appeals.map((appeal) => (
            <article key={appeal.id}>
              <h3>
                Appeal #{appeal.id} — {appeal.status}
              </h3>
              <p>Decision #{appeal.decision_id}</p>
              <p>{appeal.reason}</p>
              {appeal.appellant_id !== user.id &&
                ((moderator && appeal.status === "pending") ||
                  (admin && appeal.status === "escalated")) && (
                  <ReasonForm
                    label="Review reason"
                    actions={
                      moderator
                        ? [...reviewActions, { value: "escalated", label: "Escalate" }]
                        : reviewActions
                    }
                    onSubmit={(outcome, reason) =>
                      mutate(`/appeals/${appeal.id}`, "PATCH", { outcome, reason })
                    }
                  />
                )}
            </article>
          ))}
        </>
      )}
    </main>
  );
}
