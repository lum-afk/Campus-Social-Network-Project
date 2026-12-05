# Sila (صِلة)

Sila is a private social network for one university: verified students share posts, join
communities, prepare announcements together in real time, and request AI summaries of long
discussions. Built for AI1220 Assignment 2.

| Part | Technology | Folder |
|---|---|---|
| Backend | Python 3.13, FastAPI, SQLModel, SQLite | [`backend/`](backend/) |
| Frontend | React, Vite, React Router | [`frontend/`](frontend/) |
| Team guide | Shared rules and ownership | [`docs/blueprint.md`](docs/blueprint.md) |
| Assignment 1 proof of concept | FastAPI + HTML | [`poc/`](poc/) |

All data in this project is fictional.

## Requirements

- Python 3.13 and [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Node.js 24 and npm

## 1. Install

From the repository root (the commands end back in the repository root):

```bash
cd backend
uv sync
cd ../frontend
npm install
cd ..
```

## 2. Configure

The backend reads its settings from `backend/.env`. Start from the example, which lists every
setting with an explanation. From the repository root:

```bash
cp backend/.env.example backend/.env
```

Then set `SECRET_KEY` to a long random string. The AI settings (`LLM_*`) are optional: leave them
empty and Sila still works, only the Summarize feature reports that it is unavailable.

For local AI inference, model configuration and troubleshooting, see the
[AI discussion summarization setup guide](docs/ai-setup.md).

## 3. Run

Use two terminals, each starting in the repository root.

**Backend**, at http://127.0.0.1:8000:

```bash
cd backend
uv run uvicorn app.main:app --reload
```

The database file `backend/sila.db` is created on the first start and keeps its data after a
restart. The interactive API documentation is at http://127.0.0.1:8000/docs.

**Frontend**, at http://localhost:5173:

```bash
cd frontend
npm run dev
```

Open http://localhost:5173. The home page shows **Backend: ok** when both parts are connected.
The frontend forwards every `/api` request to the backend, so no other setup is needed.

## 4. Load demonstration data

From the repository root, with the backend stopped or running:

```bash
cd backend
uv run python -m scripts.seed
cd ..
```

It fills an empty database with fictional accounts, communities, posts, a pending report, a
pending official request and a shared draft. It refuses to run if the database already has data:
to start again, delete `backend/sila.db` first.

Every demo account uses the password `SilaDemo2026` (fictional data only):

| Email | Role | Use it to show |
|---|---|---|
| `amal@university.example` | student, organizer of Robotics Club | Posts, and live draft editing |
| `bilal@university.example` | student, second organizer of Robotics Club | The other side of live draft editing |
| `chen@university.example` | student, waiting to join Chess Society | A refused access: cannot see Chess Society posts or edit drafts |
| `dana@university.example` | student, organizer of Chess Society and Debate Club | Approving Chen's join request |
| `mona@university.example` | moderator | Reviewing the pending report |
| `majid@university.example` | moderator | Independent review of an appeal |
| `ada@university.example` | admin | Deciding Debate Club's official status |

**Live collaboration demo:** log in as Amal in one browser and as Bilal in a private window (or
another browser), open **Drafts → Spring robotics fair** in both, and save in one: the other
updates without reloading.

## 5. Run the tests

From the repository root:

```bash
cd backend
uv run pytest
cd ..
```

Each test uses its own temporary database, so the tests never touch `sila.db`.

## 6. Lint and format

Run these before opening a pull request. GitHub Actions runs the same checks on every pull
request.

**Backend**, from the repository root:

```bash
cd backend
uv run ruff check .
uv run ruff format .
cd ..
```

**Frontend**, from the repository root:

```bash
cd frontend
npm run lint
npm run format
cd ..
```

## 7. Troubleshooting

- **The page shows "The server's reply was not JSON":** restart `npm run dev`. This can happen
  after switching to an old Git branch while the frontend is running.
- **The page shows "Backend: unreachable":** check that the backend terminal is running.

`ruff check` and `npm run lint` report mistakes; `ruff format` and `npm run format` fix the layout.
