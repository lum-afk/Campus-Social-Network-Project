# Sila — AI1220 team project

University assignment: a private campus social network. We are building
Assignment 2: FastAPI backend, React frontend, SQLite, WebSockets and an LLM feature.
The Assignment 1 report and PoC (docs/report/, poc/) are context; leave poc/ unchanged.

## Source of truth
- docs/blueprint.md: tech choices, folder owners, the request pattern, conventions,
  testing and Git rules. Follow it; ask before going against it.
- Assignment 2 brief and rubric: every piece must meet them in full.

## Principle (every change must pass both checks)
1. Easy to explain: simple, not complex. Use what the course taught; give a one-sentence
   reason for anything new. The owner must be able to explain every line in an oral exam.
2. Meets the full expectations of the Assignment 2 requirements.

## Ownership
Each member is graded only on their own commits. Work only in the files owned by the
member you are helping (blueprint Section 3). Do not add another member's feature or
library. Shared files (main.py, core/, App.jsx, api.js) take one-line additions only.

## Commands
Backend (from backend/):
- Install: uv sync
- Run: uv run uvicorn app.main:app --reload   (http://127.0.0.1:8000)
- Test: uv run pytest
- Lint/format: uv run ruff check . && uv run ruff format .

Frontend (from frontend/):
- Install: npm install
- Run: npm run dev   (http://localhost:5173, proxies /api to the backend)
- Lint/format: npm run lint && npm run format

## Git and workflow
- Use one local feature branch; do not create a worktree.
- Plan first and wait for my approval before implementation.
- Commit only relevant files and describe AI assistance honestly.
- Push feature branches and create or update PRs when I explicitly request it.
- Request teammate review before merging. Never merge or force-push without my
  explicit instruction; an AI review does not replace teammate review.
- Never commit secrets, .env, sila.db, local Claude settings, the virtual environment
  or node_modules.
- Explain decisions and verification results in plain language.
