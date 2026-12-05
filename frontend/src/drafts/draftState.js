// What each server message does to the draft editor, in ONE plain function.
// It takes the current editor state and a message, and returns the new state.
// It never changes the page itself, so every rule can be read here in one place.

/** The editor state before the first message arrives. */
export const START = {
  text: "", // what is in the editor now
  baseVersion: null, // the saved version the user started editing from
  editorKey: 0, // changing it reloads the editor with new text
  dirty: false, // true when the user has unsaved changes
  saving: false, // true while waiting for the server's answer to our save
  latest: null, // a newer saved version the user has not loaded yet: {body, version}
  notice: null, // a message for the user: {kind: "info" | "success" | "error", text}
};

/** Put a saved version into the editor, replacing what is there. */
export function loadVersion(state, body, version, notice) {
  return {
    ...state,
    text: body,
    baseVersion: version,
    editorKey: state.editorKey + 1,
    dirty: false,
    saving: false,
    latest: null,
    notice,
  };
}

/**
 * Apply one server message to the editor state.
 * Simple rule: a newer version replaces your text only when you have no unsaved changes;
 * otherwise you see a notice, and you choose when to load it.
 */
export function applyMessage(state, message) {
  const newer = { body: message.body, version: message.version };

  switch (message.type) {
    case "draft.state": // first connection, or a reconnect
      if (!state.dirty) return loadVersion(state, message.body, message.version, null);
      if (message.version > state.baseVersion) {
        return {
          ...state,
          latest: newer,
          notice: {
            kind: "info",
            text: `Version ${message.version} was saved while you were offline.`,
          },
        };
      }
      return state; // reconnected and nothing changed: keep your unsaved text

    case "draft.saved":
      if (state.saving) {
        // The answer to our own save.
        return {
          ...state,
          baseVersion: message.version,
          dirty: false,
          saving: false,
          latest: null,
          notice: { kind: "success", text: `Saved as version ${message.version}.` },
        };
      }
      if (state.dirty) {
        return {
          ...state,
          latest: newer,
          notice: {
            kind: "info",
            text: `Another organizer saved version ${message.version}. Saving now will give a conflict.`,
          },
        };
      }
      return loadVersion(state, message.body, message.version, {
        kind: "info",
        text: `Updated to version ${message.version}, saved by another organizer.`,
      });

    case "draft.conflict": // someone saved first: nothing of ours was saved
      return {
        ...state,
        dirty: true,
        saving: false,
        latest: newer,
        notice: { kind: "error", text: message.detail },
      };

    case "draft.error":
      return { ...state, saving: false, notice: { kind: "error", text: message.detail } };

    default:
      return state;
  }
}
