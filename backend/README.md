# Sila backend

FastAPI + SQLModel + SQLite. How to install and start everything is in the root `README.md`.
This file explains **how the backend code is organized and where each feature lives**.

## Folder layout

The folders match the components of our Assignment 1 architecture (C1–C7).

```
backend/
├── app/
│   ├── main.py            C1 gateway: creates the app, error handlers, includes every router
│   ├── health.py          GET /api/v1/health
│   ├── core/              shared helpers used by every feature
│   │   ├── config.py      settings read from .env
│   │   ├── database.py    engine, get_session, create_tables, foreign keys on
│   │   ├── errors.py      one error format: {"detail": "Readable message"}
│   │   ├── sanitize.py    clean_html: allow-list sanitizer for rich-text HTML
│   │   ├── security.py    bcrypt password hashing, create and decode JWT tokens
│   │   └── deps.py        get_current_user, require_role
│   ├── auth/              C2 identity and access (FR-01)
│   ├── communities/       C3 communities and memberships (FR-02)
│   ├── posts/             posts, audience, likes and comments (FR-03, FR-05, FR-06)
│   ├── moderation/        reports, decisions and appeals (FR-07)
│   ├── ai/                AI discussion summarization (FR-08)
│   └── drafts/            shared drafts and live WebSocket editing (FR-04)
├── scripts/
│   └── export_openapi.py  writes docs/openapi.json
└── tests/                 one test file per feature
```

`drafts/` also has `rooms.py` (who is connected to each draft) and `ws.py` (the WebSocket channel); see `docs/websocket.md`.

## Every feature folder has the same four files

| File | What goes in it |
|---|---|
| `models.py` | Database tables (SQLModel classes with `table=True`) |
| `schemas.py` | Request and response shapes, with examples for the API specification |
| `service.py` | The rules and database work, as plain functions that are easy to test |
| `router.py` | The endpoints: read the request, check who is calling, call the service |

The `ai/` folder has no database tables, so it uses `provider.py` and `discussion.py` instead of `models.py` and `service.py`.

Every request follows the same path:
`router → get_current_user (401) → permission check (403) → service → response model`.
The backend makes every permission decision; the frontend only shows the result.

## Where each feature lives

| Feature | Endpoints | Code |
|---|---|---|
| Register with a university email | `POST /api/v1/auth/register` | `auth/service.py` → `register_user` |
| Mock email verification | `POST /api/v1/auth/verify` | `auth/service.py` → `verify_user` |
| Log in (JWT, 60 minutes) | `POST /api/v1/auth/login` | `auth/service.py` → `authenticate_user`, `core/security.py` |
| Current user | `GET /api/v1/auth/me` | `core/deps.py` → `get_current_user` |
| Password hashing | — | `core/security.py` → `hash_password`, `check_password` |
| Create, list and view communities | `POST`, `GET /api/v1/communities`, `GET /api/v1/communities/{id}` | `communities/service.py` |
| Join (open) or request (restricted) | `POST /api/v1/communities/{id}/memberships` | `communities/service.py` → `join_community` |
| Organizer approves or rejects | `GET`, `PATCH`, `DELETE /api/v1/communities/{id}/memberships/...` | `communities/service.py` → `require_organizer` |
| Official status (admin decides) | `POST /api/v1/communities/{id}/official-requests`, `GET`, `PATCH /api/v1/official-requests/...` | `communities/service.py` → `decide_official_request` |
| Create and list posts | `POST`, `GET /api/v1/posts` | `posts/service.py` |
| View, edit, delete a post | `GET`, `PATCH`, `DELETE /api/v1/posts/{post_id}` | `posts/service.py` |
| Communities a user can post to | `GET /api/v1/posts/available-communities` | `posts/service.py` |
| Who can see a post (audience) | all post endpoints | `posts/service.py` → `can_view_post` |
| Rich text cleaned before saving | — | `core/sanitize.py` → `clean_html` |
| Like and unlike | `PUT`, `DELETE /api/v1/posts/{post_id}/likes/me` | `posts/service.py` |
| Comments | `POST`, `GET /api/v1/posts/{post_id}/comments` | `posts/service.py` |
| Report content | `POST`, `GET /api/v1/moderation/reports` | `moderation/service.py` |
| Moderator decision | `POST /api/v1/moderation/reports/{report_id}/decision` | `moderation/service.py` |
| Appeals | `POST`, `GET /api/v1/moderation/appeals`, `PATCH /api/v1/moderation/appeals/{appeal_id}`, `GET /api/v1/moderation/decisions/mine` | `moderation/service.py` |
| AI discussion summary | `POST /api/v1/posts/{post_id}/summary` | `ai/router.py`, `ai/provider.py` |
| Create, list and view shared drafts | `POST`, `GET /api/v1/drafts`, `GET /api/v1/drafts/{draft_id}` | `drafts/service.py` |
| Communities the user organizes (can draft in) | `GET /api/v1/drafts/communities` | `drafts/service.py` |
| Publish a draft as a post | `POST /api/v1/drafts/{draft_id}/publish` | `drafts/service.py` |
| Live draft editing (WebSocket) | `/api/v1/drafts/{draft_id}/events?token=...` | `drafts/ws.py`, `drafts/rooms.py`, see `docs/websocket.md` |

## Shared helpers for other features

```python
from app.core.deps import get_current_user, require_role
from app.core.security import decode_access_token  # WebSocket: token -> user ID or None
from app.communities.service import is_approved_member, is_organizer, can_view_community_content
```

- `get_current_user`: the logged-in, verified user, or 401. Roles are read from the database on every request.
- `require_role(user, GlobalRole.MODERATOR, GlobalRole.ADMIN)`: 403 unless the user has one of the roles.
- `is_approved_member(session, user_id, community_id)` and `is_organizer(session, user_id, community_id)`: True or False.
- `can_view_community_content(session, user_id, community)`: open communities are visible to every verified user; restricted ones only to approved members.

## Commands (run from `backend/`)

| Task | Command |
|---|---|
| Install | `uv sync` |
| Run the API | `uv run uvicorn app.main:app --reload` (Swagger at http://127.0.0.1:8000/docs) |
| Run all tests | `uv run pytest` |
| Lint and format | `uv run ruff check .` and `uv run ruff format .` |
| Export the API specification | `uv run python -m scripts.export_openapi` |

## Tests

- `tests/conftest.py`: a fresh database for every test, plus `make_user(role=...)` and `auth_headers(user)`.
- `tests/test_auth.py`: FR-01 (registration, domain check, hashing, login, 401 and 403, token expiry).
- `tests/test_communities.py`: FR-02 (create, join, approvals, restricted content, admin-only official status).

Test names start with the requirement they prove, for example `test_fr02_non_organizer_cannot_approve_membership_request`.

## Known limitations

- **Mock email:** no email is sent. The verification token is returned by `POST /auth/register`.
- **Logout is client-side:** the browser deletes its token. A copied token stays valid until it expires (60 minutes).
- **No endpoint changes global roles:** demo moderator and admin accounts are created by the seed script.
- **Communities:** no "leave community" and no promoting other members to organizer.
- **No migrations:** after changing a table, delete `sila.db` and restart (and re-run the seed script).