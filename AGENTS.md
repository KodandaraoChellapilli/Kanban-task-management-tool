# Project Management MVP

## Business requirements
- A user can sign in.
- After sign-in, the user sees one Kanban board for their project.
- Columns are fixed in count but can be renamed.
- Cards can be created, edited, deleted, and moved with drag-and-drop.
- A sidebar AI chat can create, edit, or move one or more cards.

## MVP limitations
- Credentials are hardcoded to `user` / `password` for now.
- Exactly one board per signed-in user in MVP behavior.
- Local runtime is Docker-first.

## Technical decisions
- Frontend: Next.js (static build output).
- Backend: FastAPI serving API routes and static frontend at `/`.
- Packaging: single Docker image/container for local MVP runtime.
- Python package manager in container: `uv`.
- AI provider: OpenRouter, using `OPENROUTER_API_KEY` from root `.env`.
- Initial model: `openai/gpt-oss-120b`.
- Database: SQLite local file, auto-created if missing.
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
- Ship only requested MVP scope.
- Keep docs concise; no emojis.
- When issues appear, prove root cause before applying fixes.

## Working documentation
- Planning and execution docs live in `docs/`.
- Review `docs/PLAN.md` before implementation changes.
