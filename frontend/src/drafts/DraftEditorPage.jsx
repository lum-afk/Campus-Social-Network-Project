import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router";

import { apiFetch } from "../api.js";
import AccountBar from "../auth/AccountBar.jsx";
import RichTextEditor from "../posts/RichTextEditor.jsx";
import "../posts/posts.css";
import { START, applyMessage, loadVersion } from "./draftState.js";
import "./drafts.css";
import { useDraftSocket } from "./useDraftSocket.js";

const STATUS_TEXT = {
  connecting: "Connecting…",
  connected: "Connected: changes you save appear live for the other organizers.",
  reconnecting: "Connection lost. Reconnecting…",
  refused: "You may not edit this draft.",
};

/** Edit a draft live with the other organizers, then publish it as a post (FR-04). */
export default function DraftEditorPage() {
  const { draftId } = useParams();
  const [info, setInfo] = useState(null); // title and published status, from the REST API
  const [editor, setEditor] = useState(START);
  const [audience, setAudience] = useState("community");
  const [publishError, setPublishError] = useState("");

  // Every server message goes through applyMessage (draftState.js), which holds the rules.
  const handleMessage = useCallback((message) => {
    setEditor((previous) => applyMessage(previous, message));
  }, []);
  const { status, save } = useDraftSocket(draftId, handleMessage);

  useEffect(() => {
    apiFetch(`/drafts/${draftId}`)
      .then(setInfo)
      .catch((err) => setPublishError(err.message));
  }, [draftId]);

  function handleChange(html) {
    setEditor((previous) => ({ ...previous, text: html, dirty: true }));
  }

  function handleSave() {
    setEditor((previous) => ({ ...previous, saving: true, notice: null }));
    save(editor.baseVersion, editor.text);
  }

  function handleUseLatest() {
    setEditor((previous) =>
      loadVersion(previous, previous.latest.body, previous.latest.version, {
        kind: "info",
        text: "Loaded the latest version. Make your change again and save.",
      }),
    );
  }

  async function handlePublish() {
    setPublishError("");
    try {
      await apiFetch(`/drafts/${draftId}/publish`, {
        method: "POST",
        body: { version: editor.baseVersion, audience },
      });
      setInfo(await apiFetch(`/drafts/${draftId}`));
    } catch (err) {
      setPublishError(err.message);
    }
  }

  const published = info?.status === "published";
  const connected = status === "connected";

  return (
    <main>
      <AccountBar />
      <p>
        <Link to="/drafts">← All drafts</Link>
      </p>
      <h1>{info ? info.title : "Draft"}</h1>

      <p className={status === "refused" ? "draft-status refused" : "draft-status"} role="status">
        {STATUS_TEXT[status]}
        {connected && editor.baseVersion !== null && ` Version ${editor.baseVersion}.`}
      </p>

      {/* When access is refused, the status line above says it all; other messages would repeat it. */}
      {editor.notice && status !== "refused" && (
        <p className={editor.notice.kind === "error" ? "post-error" : "post-success"} role="alert">
          {editor.notice.text}
        </p>
      )}

      {published ? (
        <>
          <p className="post-success">
            This draft was published as a post, so it can no longer be edited.{" "}
            <Link to="/feed">See it in the feed</Link>.
          </p>
          <div className="post-body" dangerouslySetInnerHTML={{ __html: info.body }} />
        </>
      ) : (
        status !== "refused" &&
        editor.baseVersion !== null && (
          <>
            {editor.latest && (
              <p className="draft-banner">
                A newer version ({editor.latest.version}) is available.{" "}
                <button type="button" onClick={handleUseLatest}>
                  Use latest version
                </button>
              </p>
            )}

            <RichTextEditor
              key={editor.editorKey}
              initialContent={editor.text}
              onChange={handleChange}
            />

            <div className="draft-actions">
              <button
                className="post-primary-button"
                type="button"
                onClick={handleSave}
                disabled={!connected || !editor.dirty || editor.saving}
              >
                {editor.saving ? "Saving…" : "Save"}
              </button>

              <label htmlFor="publish-audience">Publish to</label>
              <select
                id="publish-audience"
                value={audience}
                onChange={(event) => setAudience(event.target.value)}
              >
                <option value="community">Community members only</option>
                <option value="university">Everyone at the university</option>
              </select>
              <button
                type="button"
                onClick={handlePublish}
                disabled={!connected || editor.dirty || editor.saving}
              >
                Publish
              </button>
            </div>
            {editor.dirty && <p className="post-meta">Save your changes before publishing.</p>}
          </>
        )
      )}

      {publishError && status !== "refused" && (
        <p className="post-error" role="alert">
          {publishError}
        </p>
      )}
    </main>
  );
}
