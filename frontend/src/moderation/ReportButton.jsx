import { useState } from "react";
import { apiFetch } from "../api.js";
import ReasonForm from "./ReasonForm.jsx";
import "./moderation.css";

export default function ReportButton({ target, id }) {
  const [open, setOpen] = useState(false);
  const [sent, setSent] = useState(false);
  if (sent) return <span role="status">Report submitted.</span>;
  return (
    <div>
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}>
        {open ? "Cancel report" : `Report ${target}`}
      </button>
      {open && (
        <ReasonForm
          label={`Reason for reporting this ${target}`}
          actions={[{ value: "report", label: "Submit report" }]}
          onSubmit={async (_, reason) => {
            await apiFetch("/moderation/reports", {
              method: "POST",
              body: { [`${target}_id`]: id, reason },
            });
            setSent(true);
          }}
        />
      )}
    </div>
  );
}
