import { useState } from "react";
import { apiFetch } from "../api.js";
import "./summary.css";

export default function DiscussionSummary({ postId }) {
  const [summary, setSummary] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function summarize() {
    if (loading) return;

    setLoading(true);
    setError("");
    setSummary("");

    try {
      const result = await apiFetch(`/posts/${postId}/summary`, {
        method: "POST",
      });

      if (
        result?.ai_generated !== true ||
        result.post_id !== postId ||
        typeof result.summary !== "string" ||
        !result.summary.trim()
      ) {
        throw new Error("The server returned an invalid summary.");
      }

      setSummary(result.summary);
    } catch (err) {
      setError(err.message || "Unable to generate a summary.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="discussion-summary" aria-label="AI discussion summary">
      <button
        type="button"
        className="post-secondary-button"
        disabled={loading}
        onClick={summarize}
      >
        {loading
          ? "Generating summary..."
          : summary
            ? "Regenerate summary"
            : "Summarize discussion"}
      </button>

      {loading && <p role="status">Generating an AI summary. Please wait.</p>}

      {error && (
        <p className="post-error" role="alert">
          {error} You can still read the original discussion.
        </p>
      )}

      {summary && (
        <div className="ai-summary-result" aria-live="polite">
          <strong>AI-generated summary</strong>
          <p>{summary}</p>
          <small>AI summaries may contain inaccuracies. Refer to the original discussion.</small>
          <button type="button" className="post-secondary-button" onClick={() => setSummary("")}>
            Dismiss summary
          </button>
        </div>
      )}
    </section>
  );
}
