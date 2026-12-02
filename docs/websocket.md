# WebSocket channel: shared drafts

> **Status:** contract agreed. The endpoint is built after login (Fatima) is merged. This file and
> the code are updated together in the same pull request, so they always match.

Organizers of a community edit an announcement draft together. When one organizer saves, everyone
connected to that draft sees the new version at once, without reloading the page.

---

## 1. Connecting and authenticating

```
ws://localhost:5173/api/v1/drafts/{draft_id}/events?token=<login token>
```

- `{draft_id}`: the draft to edit, for example `42`.
- `token`: the same login token the page sends to the REST API.

**Why the token is in the URL:** a browser cannot send an `Authorization` header when it opens a
WebSocket, so the token travels as a query parameter (the brief allows this). The downside is that
URLs can appear in server logs, which is one reason login tokens expire after 60 minutes.

In the browser:

```js
const socket = new WebSocket(`ws://${location.host}/api/v1/drafts/42/events?token=${token}`);
```

### What the server checks when you connect

1. The token is valid and not expired.
2. The draft exists.
3. You are an **approved organizer** of the draft's community. These are the same rules the REST
   API uses for drafts.

| Result | What happens |
|---|---|
| All checks pass | You join the draft's room and immediately receive `draft.state` |
| Bad or missing token | You receive `draft.error` with code `unauthorized`, then the server closes with code `1008` |
| Draft missing, or you are not an approved organizer | You receive `draft.error` with code `forbidden`, then the server closes with code `1008` |

A missing draft and a draft you may not open get the **same** answer, so outsiders cannot learn
which drafts exist (the same idea as the REST API answering `404`).

**When your token expires while you are connected:** the open connection stays open, but the
server still checks your access in the database on every save and before every update it sends
you (Section 4). A new connection needs a valid token.

---

## 2. Message format

Every message is a JSON object with a `type` field. The type decides which other fields it has.

### Server → you: `draft.state`

Sent once, right after you join. It is the latest saved version of the draft.

```json
{"type": "draft.state", "draft_id": 42, "body": "<p>Club meeting at 4 pm.</p>", "version": 7}
```

### You → server: `draft.save`

Save your edited text. `version` is the version you started editing from.

```json
{"type": "draft.save", "version": 7, "body": "<p>Club meeting at <strong>5 pm</strong>.</p>"}
```

- `body`: rich text (HTML). The server cleans it with the same allow-list as posts before saving.
  At most 2,000 visible characters. An empty draft may be saved, but cannot be published.
- **One save at a time:** the page disables its Save button until the reply arrives.

### Server → everyone in the room: `draft.saved`

Your save worked. Everyone connected to the draft, including you, receives the new version.

```json
{"type": "draft.saved", "draft_id": 42, "body": "<p>Club meeting at <strong>5 pm</strong>.</p>", "version": 8}
```

The version goes up by 1 with every successful save.

### Server → you only: `draft.conflict`

Someone saved first, so your `version` is out of date. Nothing was overwritten. You receive the
newer version to review, then you can save again from it.

```json
{"type": "draft.conflict", "draft_id": 42, "body": "<p>Club meeting at 4 pm in room 12.</p>", "version": 8, "detail": "Someone saved a newer version. Review it and save again."}
```

### Server → you only: `draft.error`

Something went wrong. See Section 3 for the codes.

```json
{"type": "draft.error", "code": "invalid_message", "detail": "Unknown message type: draft.delete"}
```

---

## 3. Errors and closing

### Error codes in `draft.error`

| Code | Meaning | Connection after the error |
|---|---|---|
| `unauthorized` | Bad, missing or expired token when connecting | Closed with `1008` |
| `forbidden` | You may not open this draft, or you lost access while connected | Closed with `1008` |
| `invalid_message` | The message is not valid JSON, has an unknown `type`, or has wrong or missing fields | **Stays open**; fix the message and send again |
| `save_failed` | The database could not save. Nothing was changed and nothing was sent to others | **Stays open**; try saving again |

`detail` is always a readable message, like the REST API's `{"detail": "..."}` format.

### Close codes

| Code | Meaning |
|---|---|
| `1000` | Normal close: you closed the page or the connection on purpose |
| `1008` | Policy violation: refused at connection, or access lost while connected |

---

## 4. The three required situations

**1. Two organizers save at the same time.** Both started from version 7. The database saves only
if the version is still 7, so exactly one save wins and becomes version 8 (`draft.saved` to
everyone). The other receives `draft.conflict` with version 8. No change is ever silently lost.
A save that is retried after it already worked also receives `draft.conflict`, because its
version is now out of date; the body in that reply is the retried text itself.

**2. The connection drops and comes back.** The page reconnects by itself, waiting a little longer
after each failed try (1, 2, 4, 8 … up to 30 seconds) plus a small random extra of up to one second
(called jitter). Doubling the wait gives the server time to recover; the random extra spreads out
pages that dropped at the same moment, so they do not all retry together. A reconnect is simply a new join: the server checks access again and sends `draft.state`,
so the page always continues from the latest saved version.

**3. A user who is not allowed.** They are refused when connecting (Section 1). If they lose
access while connected, for example an organizer removes them from the community, the server
notices before sending them the next update or accepting their next save: they receive
`draft.error` with code `forbidden` and are disconnected with `1008`. They never receive a version
saved after they lost access.
