# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Run all commands from the repository root unless noted.

**Local dev (frontend only):**
```
npm run install:all     # install root + frontend deps
npm run dev             # Next.js dev server
npm run lint            # ESLint
npm run typecheck       # tsc --noEmit
npm run test:unit       # vitest (run from root)
npm run test:e2e        # Playwright
npm run test:unit -- --coverage   # with coverage report
```

**Docker (canonical runtime):**
```
npm run docker:start    # build + start container at http://localhost:8000
npm run docker:stop     # tear down container
```

Platform-native alternatives (no npm required): `scripts/start-mac.sh`, `scripts/start-linux.sh`, `scripts/start-windows.ps1` and matching stop scripts.

**Backend debug only:**
```
npm run backend:run     # uvicorn directly (no static assets)
```

**Backend tests:**
```
pip install -e "backend[test]"   # once, installs pytest + httpx
python -m pytest backend/tests   # run from repository root
```

**Single test file (from `frontend/`):**
```
npx vitest run src/lib/kanban/reducer.test.ts
```

## Architecture

> In progress: real user accounts (Part 11) are done. Multiple boards per user (Part 12) are
> not — each user still has exactly one board. Update the Data flow description below once
> Part 12 lands.

Single Docker image: Next.js builds a static export (`frontend/out`), which the Dockerfile copies into `backend/static`. FastAPI serves the static files at `/` and API routes at `/api/*`.

**Auth**: real accounts in a `users` table (`username` unique, PBKDF2-HMAC password hash with a per-user random salt — see `backend/app/security.py`). `POST /api/register` creates an account (min 8-char password, rejects duplicate usernames with 409); `POST /api/login` verifies stored credentials. Both set a `pm_session` cookie mapping to an in-memory session token → user id (`backend/app/session.py`); sessions are process-local, so restarting the backend signs everyone out. All API routes check this cookie. The frontend verifies auth on mount via `GET /api/me` and redirects to `/login` on failure; the login page offers a sign-in/create-account toggle. A default `user` / `password` account is still seeded on first startup for local dev continuity.

**Data flow**: On load, the frontend fetches `GET /api/board/me` and hydrates the reducer. Every board mutation calls `boardReducer` locally (optimistic), then persists via `POST /api/board/me`. Board state is stored in SQLite (`backend/app/db.py`), one board per user, auto-created on registration — the seeded `user` account gets demo cards, new accounts start with empty columns.

**AI sidebar**: `POST /api/ai/board` sends the current board JSON + conversation history to OpenRouter (model `openai/gpt-oss-120b`). The backend enforces read-only: any AI response containing a `boardUpdate` key is rejected with 400. Requires `OPENROUTER_API_KEY` in root `.env`. Expected AI response shape (defined in `docs/ai-schema.md`):
```json
{ "response": "string", "insights": { "summary": "...", "risk": "..." } }
```

## Frontend structure

- `src/app/page.tsx` — main board page: auth check, board load, persist-on-change, logout
- `src/app/login/page.tsx` — sign-in / create-account form (toggle between the two modes)
- `src/components/kanban/` — `Board`, `Column`, `Card`, `NewCardForm` (drag-and-drop via `@dnd-kit`)
- `src/components/ai/ChatSidebar.tsx` — read-only AI chat panel
- `src/lib/kanban/reducer.ts` — all board mutations as a pure reducer (`hydrateBoard`, `renameColumn`, `addCard`, `deleteCard`, `moveCard`)
- `src/lib/kanban/types.ts` — `BoardState`, `Card`, `Column`, `MoveCardPayload`, `AddCardPayload`
- `src/lib/kanban/seed.ts` — creates initial board state when no server data is available

## Backend structure

- `backend/app/main.py` — creates the FastAPI app, registers the startup hook, includes routers, mounts static files
- `backend/app/config.py` — constants (static dir, session cookie name, OpenRouter URL/model)
- `backend/app/security.py` — password hashing (`hash_password`, `verify_password`; PBKDF2-HMAC-SHA256, per-user salt)
- `backend/app/session.py` — in-memory session store and auth checks (`create_session`, `destroy_session`, `is_authenticated`, `get_authenticated_username`, `resolve_authorized_username`)
- `backend/app/schemas.py` — all Pydantic request/response models
- `backend/app/board_validation.py` — `validate_board_payload`
- `backend/app/openrouter_client.py` — OpenRouter HTTP client (`request_openrouter_messages`, `extract_openrouter_content`)
- `backend/app/routers/` — one `APIRouter` per resource area: `health.py`, `auth.py` (register/login/logout/me), `board.py`, `ai.py`, `frontend.py` (root/login page)
- `backend/app/db.py` — SQLite initialization, user accounts, board read/write for a username

## Testing requirements

- Unit test coverage minimum: **80%** (statements, branches, functions, lines)
- Any change to `src/lib/kanban/` must include or update unit tests
- Coverage reports written to `frontend/coverage/`
- Before PRs: run `npm run test:unit -- --coverage`, `npm run lint`, `npm run typecheck`

## Color scheme

- Accent yellow: `#ecad0a`
- Blue primary: `#209dd7`
- Purple secondary: `#753991`
- Dark navy: `#032147`
- Gray text: `#888888`

Do not change app-wide color variables without explicit approval.

## Key constraints

- Multi-user, multi-board scope (expanded 2026-08-06 with explicit user approval — see
  `docs/PLAN.md` Parts 11–14). Fixed column count per board (columns are renameable).
  No board sharing/collaboration between users, and no roles/permissions beyond ownership.
- Backend business logic changes require backend unit tests. AI endpoint must never apply board mutations.
- Review `docs/PLAN.md` before implementation changes.
- As Parts 11–14 land, keep the Architecture/Frontend/Backend structure sections below
  accurate to the real code — don't let them describe a stale pre-expansion state.

## Engineering principles

- Keep solutions simple; no over-engineering, no unnecessary defensive code.
- Prove root cause before applying fixes — don't guess and patch.
- Ship against `docs/PLAN.md`; resist undocumented scope creep beyond its parts.

---

## Related documents

`AGENTS.md` and `docs/PLAN.md` are no longer mirrored verbatim in this file — with heavy,
iterative changes now landing in both (multi-user/multi-board build-out), a frozen copy here
would go stale immediately and mislead more than it helps. Read them directly:

- **`AGENTS.md`** — business requirements, current limitations, technical decisions
  (including the auth/board data-model choices), canonical run contract. Source of truth
  for product scope.
- **`docs/PLAN.md`** — the full part-by-part checklist. Parts 1–10 (original single-user
  MVP) are complete. Parts 11–14 (real user accounts, multiple boards per user, card
  metadata/search, testing/CI hardening) are the active work — check them off as substeps
  land, and add new parts here rather than doing undocumented scope work.

Resolved discrepancy: an earlier version of `AGENTS.md` said the AI sidebar "can create,
edit, or move one or more cards." That was stale even under the original MVP — the AI
endpoint has always been enforced as read-only (see Architecture above and
`docs/PLAN.md` Part 9), and `AGENTS.md` now reflects that correctly.
