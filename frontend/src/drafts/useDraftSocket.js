// Custom hook: keeps one WebSocket connection to a draft (contract: docs/websocket.md).
// It connects, passes every server message to the page, reconnects after a drop,
// and closes the connection when the page is left (the effect's cleanup).

import { useEffect, useRef, useState } from "react";

import { getToken } from "../auth/session.js";

const POLICY_VIOLATION = 1008; // the server refused us: do not reconnect
const MAX_WAIT_MS = 30000;

/**
 * Connect to a draft's live channel.
 * @param {number|string} draftId - The draft to edit.
 * @param {(message: object) => void} onMessage - Called with every message from the server.
 *   Keep it stable (useCallback), or the connection restarts on every render.
 * @returns {{status: string, save: (version: number, body: string) => void}}
 *   status: "connecting", "connected", "reconnecting" or "refused".
 */
export function useDraftSocket(draftId, onMessage) {
  const [status, setStatus] = useState("connecting");
  const socketRef = useRef(null);

  useEffect(() => {
    let attempt = 0;
    let retryTimer = null;
    let stopped = false; // true once the page is left, so we stop reconnecting

    function connect() {
      const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
      const url = `${protocol}//${window.location.host}/api/v1/drafts/${draftId}/events?token=${getToken()}`;
      const socket = new WebSocket(url);
      socketRef.current = socket;

      socket.onmessage = (event) => {
        const message = JSON.parse(event.data);
        if (message.type === "draft.state") {
          attempt = 0; // connected again: reset the waiting time
          setStatus("connected");
        }
        onMessage(message);
      };

      socket.onclose = (event) => {
        if (stopped) return;
        if (event.code === POLICY_VIOLATION) {
          setStatus("refused");
          return;
        }
        // Wait longer after each failed try (1, 2, 4, 8 ... up to 30 s), plus a random
        // extra second (jitter), so many pages do not all retry at the same moment.
        setStatus("reconnecting");
        const wait = Math.min(1000 * 2 ** attempt, MAX_WAIT_MS) + Math.random() * 1000;
        attempt += 1;
        retryTimer = setTimeout(connect, wait);
      };
    }

    connect();

    // Cleanup: runs when the page is left or the draft changes.
    return () => {
      stopped = true;
      clearTimeout(retryTimer);
      socketRef.current?.close(1000);
    };
  }, [draftId, onMessage]);

  /** Send a save. version is the version the user started editing from. */
  function save(version, body) {
    socketRef.current?.send(JSON.stringify({ type: "draft.save", version, body }));
  }

  return { status, save };
}
