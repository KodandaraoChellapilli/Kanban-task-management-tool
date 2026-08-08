# Project Management Application

Originally scoped as an MVP (single hardcoded user, one board). Expanded on 2026-08-06,
with explicit user approval, into a multi-user, multi-board project management app.
See `docs/PLAN.md` Parts 11–14 for the active build-out checklist.

## Business requirements
- A user can create an account and sign in.
- After sign-in, a user sees a list of their own Kanban boards, and can create, rename,
  and delete boards.
- Each board has columns (fixed count per board, but renameable) and cards.
- Cards can be created, edited, deleted, and moved with drag-and-drop.
- Cards support optional metadata: due date, priority, and assignee (free text).
- A user can search/filter cards within a board.
- A sidebar AI chat can analyze the active board and answer questions; it is read-only
  and must never create, edit, move, or delete cards or columns.

## Current limitations
- Boards are private to their owner; no sharing/collaboration between users yet.
- No password reset or email verification — username + password accounts only.
- Local runtime is Docker-first.

## Technical decisions
- Frontend: Next.js (static build output).
- Backend: FastAPI serving API routes and static frontend at `/`.
- Packaging: single Docker image/container for local runtime.
- Python package manager in container: `uv`.
- AI provider: OpenRouter, using `OPENROUTER_API_KEY` from root `.env`.
- Initial model: `openai/gpt-oss-120b`.
- Database: SQLite local file, auto-created if missing.
- Auth: `users` table with per-user random salt + `hashlib.pbkdf2_hmac` password hashes
  (no new external auth dependency). Session cookie maps to a user id.
- Boards: `boards` table (`id`, `user_id`, `name`, `board_json`, timestamps) — one row
  per board, keeping the existing board JSON shape inside `board_json` rather than fully
  normalizing columns/cards into their own tables. Ownership is enforced on every read/write.
- Platform scripts: `scripts/` contains start/stop scripts for Windows, macOS, Linux.

## Canonical run contract (root-first)
- Run all project-level commands from the repository root.
- Canonical startup path is Docker:
  - `npm run docker:start`
  - App served on `http://localhost:8000`
- Canonical stop path:
  - `npm run docker:stop`
- Direct backend run is allowed only for debugging:
  - `npm run backend:run`

## Starting point
- The current frontend in `frontend/` began as a standalone demo.
- Current implementation work must keep converging toward backend-served static delivery.

## Color scheme
- Accent yellow: `#ecad0a`
- Blue primary: `#209dd7`
- Purple secondary: `#753991`
- Dark navy: `#032147`
- Gray text: `#888888`

## Engineering standards
- Use current stable and idiomatic tooling.
- Keep solutions simple; no over-engineering and no unnecessary defensive code.
- Ship features incrementally against `docs/PLAN.md`; avoid speculative scope beyond it.
- Keep docs concise; no emojis.
- When issues appear, prove root cause before applying fixes.

## Working documentation
- Planning and execution docs live in `docs/`.
- Review `docs/PLAN.md` before implementation changes.
