# Sila — Assignment 2 Blueprint

**Status: DRAFT for team review.** When a teammate approves the pull request, this becomes the guide all four of us follow.

**Why this file exists:** we each own a part of Sila and are graded on it in the oral exam. If we all build the same way, the parts fit together, every member can explain the code, and the examiner sees one clear architecture.

---

## 1. Golden rules

**Our principle — every piece must pass two checks:**

1. **Easy to explain:** it is built in a simple, non-complex way, so its owner can explain it easily.
2. **Meets the full expectations:** it fully meets the Assignment 2 requirements and rubric.

Simple is never an excuse to skip a requirement, and meeting a requirement is never an excuse for complex code.

1. **Simple beats clever.** Use only what the course taught. If you need something new, write one sentence explaining why.
2. **One pattern everywhere.** Every feature has the same files and the same request flow (Section 4). If you can explain one endpoint, you can explain all of them.
3. **The backend decides.** Every permission and rule is checked on the server. The frontend only makes things easy to use.
4. **Every rule = one function + one test**, named after the requirement it proves (Section 6).
5. **Small steps.** Build a little, run it, see it work, commit it.
6. **You must understand every line you commit.** AI tools may help, but you read, run and test the output, and you say so in the commit or pull request.

---

## 2. Technology choices

| Part | Choice | Why (one sentence) | Changed from Assignment 1? |
|---|---|---|---|
| Backend | Python 3.13 + **FastAPI** | Required by the brief; taught in lectures 15–16. | No |
| Database | **SQLite** (one file) | The brief allows it, and a fresh clone runs with no database server to install. | **Yes** (was PostgreSQL), needs an ADR |
| Database code | **SQLModel** | Tables are written like the Pydantic models we already know, so there is less code to explain. | New |
| Settings | **pydantic-settings** | Reads `.env` into one typed `Settings` object, the same way Pydantic reads JSON. | New |
| Passwords | **bcrypt** | Two calls: `hashpw` to store, `checkpw` to compare. Only hashes are saved. bcrypt reads at most 72 bytes, so passwords are limited to 8–64 characters. | No |
| Login | **JWT bearer token** (PyJWT) | Exactly lecture 16, and it can also be sent to the WebSocket as `?token=`. | **Yes** (was cookie session), needs an ADR |
| Live updates | **FastAPI WebSocket**, rooms kept in memory | Exactly lecture 17; one backend process is enough. | No |
| Frontend | **React + Vite**, plain JavaScript, `useState` / `useEffect`, `fetch` | Exactly lectures 18–19. No Redux, no TypeScript. | No |
| Pages | **React Router** | We need several pages (login, feed, community, draft); this is the standard way. | New |
| Rich-text editor | **TipTap** (`@tiptap/react` with StarterKit; add the Link extension if StarterKit does not already include it) | Gives bold, headings, lists and links, and returns HTML. | New (proposal) |
| Rich-text safety | **nh3** allow-list sanitizer on the backend | Named in the brief; removes anything not on our list, so scripts cannot run. | No (A1 promised server cleaning) |
| AI | **openai** Python SDK with a configurable base URL | Lecture 20; works with LM Studio, OpenRouter or OpenAI by changing settings only. | No |
| Python tools | **uv**, **Ruff** (lint + format), **pytest** | Taught in lecture 1; one tool each. | PoC used pip |
| JavaScript tools | **ESLint** + **Prettier** | Required by the brief; ESLint comes with the Vite template. | New |
| CI | **GitHub Actions** | Runs lint and tests on every pull request, as in Assignment 1. | No |

**Not in this release (keep it simple):** refresh tokens, database migrations (Alembic), real email sending, a message broker, Docker, public hosting.

---

## 3. Repository structure and owners

Each backend folder matches one component from our Assignment 1 design (C1–C7), so **the code structure matches the architecture diagram**.

```
Campus-Social-Network-Project/
├── README.md                  # how to install, configure, run, seed, test   (Mohammed)
├── CLAUDE.md                  # instructions for AI tools; updated for Assignment 2 (Mohammed)
├── poc/                       # Assignment 1 proof of concept, kept unchanged
├── backend/
│   ├── README.md              # how the backend code is organized           (Fatima)
│   ├── .env.example           # every setting, no real secrets              (Mohammed)
│   ├── pyproject.toml, uv.lock
│   ├── app/
│   │   ├── main.py            # C1: creates the app, adds routers, error handler
│   │   ├── core/              # shared helpers used by every feature
│   │   │   ├── config.py      # Settings read from .env                      (Mohammed)
│   │   │   ├── database.py    # engine, get_session, create tables, foreign keys ON (Mohammed)
│   │   │   ├── errors.py      # one error format for the whole API          (Mohammed)
│   │   │   ├── security.py    # hash/check password, create/read JWT        (Fatima)
│   │   │   ├── deps.py        # get_current_user, role checks               (Fatima)
│   │   │   └── sanitize.py    # clean_html() with the nh3 allow-list        (to confirm)
│   │   ├── auth/              # C2 identity: register, verify, login        (Fatima)
│   │   ├── communities/       # C3 communities, memberships, official status (Fatima)
│   │   ├── posts/             # C4 posts, audience, likes, comments          (Fatma)
│   │   ├── drafts/            # C5 shared drafts + WebSocket                 (Mohammed)
│   │   ├── moderation/        # C6 reports, decisions, appeals, audit        (Salama)
│   │   └── ai/                # C7 discussion summaries                     (Salama)
│   ├── scripts/
│   │   ├── seed.py            # loads fictional demo data                   (Mohammed)
│   │   └── export_openapi.py  # writes docs/openapi.json                    (Fatima)
│   └── tests/                 # one test file per feature, owned by its author
├── frontend/
│   ├── README.md              # how the frontend code is organized          (Fatma)
│   ├── vite.config.js         # dev proxy: /api → backend (no CORS needed)
│   └── src/
│       ├── main.jsx, App.jsx  # app entry and page routes
│       ├── api.js             # ONE fetch helper: adds the token, reads errors
│       ├── components/        # shared: RichTextEditor, RichTextView
│       └── auth/ communities/ posts/ drafts/ moderation/ ai/   # pages per feature
└── docs/
    ├── blueprint.md           # this file
    ├── openapi.json           # exported API specification                  (Fatima)
    ├── websocket.md           # WebSocket channel specification             (Mohammed)
    ├── requirements-status.md # status + evidence for every FR and story    (Fatma)
    ├── adr/                   # architecture decision records               (Salama)
    ├── diagrams/              # Mermaid sources, kept matching the code     (Salama)
    └── summary.pdf            # max 3 pages, with the ownership table       (Fatma)
```

**Every backend feature folder has the same four files:**

| File | What goes in it |
|---|---|
| `models.py` | Database tables (SQLModel classes with `table=True`) |
| `schemas.py` | Request and response shapes (Pydantic models with examples) |
| `service.py` | Rules and database work: plain functions that are easy to test |
| `router.py` | The endpoints: read the request, call the service, return the response |

**The database file** `backend/sila.db` is created on startup and is never committed. SQLite ignores foreign keys unless each connection runs `PRAGMA foreign_keys=ON`; `database.py` does this once for everyone, so broken links (for example a like on a post that does not exist) are refused by the database too. If you change a table during development, delete `sila.db` and run the seed script again (we use no migrations).

---

## 4. The one pattern: how every request flows

```
request → router → check who is calling (get_current_user)
                 → check permission (role / owner / member / audience)
                 → service function (rules + database)
                 → response model (only the allowed fields leave)
```

Example shape (illustration only; names may change):

```python
# posts/router.py
@router.delete(
    "/posts/{post_id}",
    status_code=204,
    summary="Delete a post",
    responses={401: {"description": "Not logged in"},
               403: {"description": "Not the author"},
               404: {"description": "Post not found or not visible"}},
)
def delete_post(post_id: int,
                user: User = Depends(get_current_user),
                session: Session = Depends(get_session)):
    """Delete a post. Only its author may delete it."""
    post = service.get_visible_post(session, user, post_id)   # 404 if missing or hidden from this user
    if post.author_id != user.id:
        raise HTTPException(status_code=403, detail="Only the author can delete this post.")
    service.delete_post(session, post)
```

---

## 5. Shared conventions

### 5.1 API
- All routes start with `/api/v1` (as in Assignment 1).
- JSON in, JSON out. IDs are integers. Times are UTC, in ISO format.
- **One error format everywhere:** `{"detail": "Readable message"}`. Validation errors (422) are converted to this same format by `core/errors.py`.
- Status codes (from Assignment 1): `200` read/update, `201` created, `204` deleted, `401` not logged in, `403` not allowed, `404` not found **or not visible to you**, `409` conflict (for example an outdated draft), `422` invalid input, `502/503/504` AI provider failed, unavailable or timed out.
- **403 or 404?** If the user is not allowed to *see* something at all, answer `404`, so outsiders cannot even learn that it exists. If they can see it but are not allowed to *do* the action (for example deleting someone else's post), answer `403`.

### 5.2 Login and roles
- The browser sends `Authorization: Bearer <token>` on every request (`api.js` adds it).
- The token holds only the user's ID and an expiry time (60 minutes). **The server looks up the user's current roles in the database on every request**, so a role change takes effect at once.
- `get_current_user` (in `core/deps.py`) returns the user, or 401. Every protected route uses it.
- **Global role** (`User.global_role`): `student`, `moderator` or `admin`.
- **Community role** (`Membership.role`): `member` or `organizer`, with `Membership.status`: `pending` or `approved`.
- Permission helpers live in **one place each**, and everyone reuses them:
  - `is_approved_member(...)`, `is_organizer(...)` in `communities/service.py` (Fatima)
  - `can_view_post(...)` in `posts/service.py` (Fatma), also used by comments, likes, reports and AI.

### 5.3 Rich text
- The editor sends HTML. The backend runs `clean_html()` **before saving**. The database only ever holds cleaned HTML.
- Allow-list: `p, br, hr, strong, em, u, s, h1, h2, h3, ul, ol, li, blockquote, code, pre, a`. The only attribute allowed is `href` on `a`, and links may only use `http`, `https` or `mailto`. Tags outside the list are removed, but their text is kept.
- Length limits count **visible text only**, after trimming: posts 1–2000, comments 1–500 (comments are plain text). "Visible text" means the tags are removed and codes such as `&amp;` are turned back into the character `&`, so one typed character always counts as one.
- The frontend shows rich text **only** through `RichTextView`, which displays HTML that came from our backend. Everything else is shown as normal JSX text, which React escapes automatically.

### 5.4 Naming and code style
- Python: `snake_case` functions, `PascalCase` classes, `UPPER_SNAKE_CASE` constants. Ruff checks and formats.
- JavaScript: `camelCase` variables, `PascalCase` components. ESLint checks, Prettier formats.
- Every public function, class and endpoint has a docstring. Comments explain **why**, not what.

---

## 6. Testing

**Tools:** pytest and FastAPI `TestClient` (it can also open WebSockets). One command: `uv run pytest` from `backend/`.

**Each test gets a fresh, empty database**, so tests never depend on each other (lecture 10: fixtures and isolation). Shared fixtures in `tests/conftest.py`: `client`, `session`, `make_user(role=...)`, `auth_headers(user)`.

**Test names point to the requirement they prove**, so `requirements-status.md` can link to them:

```
test_fr05_outsider_cannot_read_community_post
test_fr04_outdated_draft_save_is_refused
test_fr08_summary_fails_cleanly_when_model_times_out
```

**Methods we use (all from lecture 10):**

| Method | Where we use it |
|---|---|
| Access tests for each kind of caller (no token → 401, wrong role or not owner → 403, hidden → 404, allowed → 2xx) | Every protected endpoint, by calling the API directly like curl would |
| Equivalence partitions + boundary values | Limits: post 2000/2001, comment 500/501, appeal day 7 / day 8 |
| Integration tests through the real API and database | Main flows (create post → feed shows it) |
| WebSocket test with `client.websocket_connect(...)` | Live update between two connections, conflict, refused join |
| Test double (fake model) | AI feature: a fake that returns fixed answers, a bad answer and a timeout, so no real model is needed |
| Regression test | Every bug we fix gets a test that would have caught it |

---

## 7. Git and teamwork

- **Before your first commit:** set your own name and university email in Git, and add that email to your GitHub account (otherwise your work does not count as yours).
- **Branches:** `feature/<area>-<short-name>`, for example `feature/auth-login`, `feature/drafts-websocket`.
- **Commits:** one reviewable change each. Summary in the imperative, under ~50 characters (`Add outdated-save check to drafts`), then a body explaining **why** if it is not obvious. When working together, add `Co-authored-by: Name <email>`.
- **AI disclosure:** if an AI tool wrote part of a change, add a line such as `AI-assisted: Claude Code drafted the handler; I reviewed it, ran the tests and checked it against the contract.`
- **Pull requests:** what changed and why, the linked issue or requirement ID, how it was tested, and AI use. **One teammate must approve before merging. No direct pushes to `main`.**
- **Never commit:** `.env`, `sila.db`, `.venv/`, `node_modules/`, API keys.

### Definition of Done (check before asking for review)
- [ ] **Easy to explain:** the code is simple, not complex, and I can explain it easily.
- [ ] **Meets the full expectations:** it fully meets the Assignment 2 requirement it implements.
- [ ] Works in the browser, and the backend enforces the permission.
- [ ] Tests for the rule and the access check pass.
- [ ] Ruff, ESLint and Prettier run clean.
- [ ] Each endpoint has a summary, a docstring, examples and its error responses (for `openapi.json`).
- [ ] `requirements-status.md` updated, plus diagrams or ADRs if the design changed.

---

## 8. The five full-mark safeguards

| # | Safeguard | Rubric line it protects |
|---|---|---|
| 1 | **Live updates re-check access before each message is sent.** A user who loses access stops receiving updates, even while connected. | Real-Time Collaboration |
| 2 | **Links are limited to `http`, `https` and `mailto`** in `clean_html()`, and HTML is cleaned before saving. | Core Functionality |
| 3 | **Every endpoint is documented in the code**, and `scripts/export_openapi.py` regenerates `docs/openapi.json` before submission. | API Specification |
| 4 | **Diagrams are Mermaid files in `docs/diagrams/`**, updated in the same pull request as the code they describe. | Architecture as Built |
| 5 | **Tests are named after requirement IDs**, and we test a **fresh clone on another laptop** before tagging `assignment-2`. | Requirements Status, READMEs |

---

## 9. Build order

```
M0  Setup (Mohammed)        empty backend + frontend run, CI green, .env.example
        │
M1  Login (Fatima)          register, verify (mock email), login, get_current_user
        │                   → unblocks everyone
        ├─────────────┬─────────────────┬─────────────────┐
M2  Communities      Posts + audience    Drafts (REST)      Reports
    (Fatima)         (Fatma)             (Mohammed)         (Salama)
        │                 │                   │                 │
M3  Approvals,       Likes, comments     WebSocket live      Moderation, appeals,
    official status  (Fatma)             updates (Mohammed)  AI summaries (Salama)
        └─────────────┴─────────────────┴─────────────────┘
M4  Demo data, docs, diagrams, requirements status, fresh-clone test, tag assignment-2
```

**Agreed connection points, so nobody is blocked:**
- Fatima → everyone: `get_current_user` and `decode_access_token(token) -> user_id` (the WebSocket uses the second one).
- Fatima → Fatma, Mohammed, Salama: `is_approved_member()` and `is_organizer()`.
- Fatma → Mohammed: `create_post(...)`, called when a draft is published.
- Fatma → Salama: `can_view_post(...)`, used to choose what the AI may read and what users may report.

---

## 10. Changes from Assignment 1 (for the summary and ADRs)

| Change | Reason | Record |
|---|---|---|
| PostgreSQL → SQLite | Allowed by the brief; a fresh clone runs with no database server | Update ADR-02 |
| Cookie session → JWT bearer token | Taught in lecture 16; works for REST and the WebSocket (`?token=`) | New ADR |
| Rich text stored as HTML cleaned by nh3 | Brief requires an allow-list sanitizer; one function for posts and drafts | New ADR |
| Diagrams kept as Mermaid in the repo (Canva figures stay for Assignment 1) | Easier to keep matching the code | Note in summary |

---

## 11. Open questions for the team

1. **Appeals (FR-07):** not in anyone's list yet. Proposal: Salama, with moderation.
2. **Admin approval of official communities (FR-02):** proposal: Fatima, with communities.
3. **Audit records (NFR-09):** proposal: Salama, with moderation decisions.
4. **`clean_html()` owner:** needed by posts and drafts. Proposal: Fatma writes it, Mohammed reuses it.
5. **Must-have list:** the brief grades "Must-have" requirements, but Assignment 1 had no MoSCoW labels. Fatma to propose the list in `requirements-status.md`.
6. **Editor:** confirm TipTap, or suggest another.
7. **Email verification mock:** proposal: the backend prints the verification link in its console (no real email), as allowed in Assignment 1.
