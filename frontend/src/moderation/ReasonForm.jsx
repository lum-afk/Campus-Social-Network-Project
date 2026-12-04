import { useState } from "react";

export default function ReasonForm({ label, actions, onSubmit }) {
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  async function submit(event) {
    event.preventDefault();
    if (busy || !reason.trim()) return;
    const action = event.nativeEvent.submitter?.value ?? actions[0].value;
    setBusy(true);
    setMessage("");
    try {
      await onSubmit(action, reason.trim());
      setReason("");
      setMessage("Submitted successfully.");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <form className="moderation-form" onSubmit={submit}>
      <label>
        {label}
        <textarea
          required
          maxLength={500}
          value={reason}
          disabled={busy}
          onChange={(event) => setReason(event.target.value)}
        />
      </label>
      <div>
        {actions.map((action) => (
          <button
            key={action.value}
            type="submit"
            value={action.value}
            disabled={busy || !reason.trim()}
          >
            {action.label}
          </button>
        ))}
      </div>
      {message && <p role="status">{message}</p>}
    </form>
  );
}
