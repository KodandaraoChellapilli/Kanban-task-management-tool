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

**Single test file (from `frontend/`):**
```
npx vitest run src/lib/kanban/reducer.test.ts
```

## Architecture

Single Docker image: Next.js builds a static export (`frontend/out`), which the Dockerfile copies into `backend/static`. FastAPI serves the static files at `/` and API routes at `/api/*`.

**Auth**: hardcoded credentials `user` / `password`. A session cookie `pm_session` is set on `POST /api/login`. All API routes check for this cookie. The frontend verifies auth on mount via `GET /api/me` and redirects to `/login` on failure.

**Data flow**: On load, the frontend fetches `GET /api/board/me` and hydrates the reducer. Every board mutation calls `boardReducer` locally (optimistic), then persists via `POST /api/board/me`. Board state is stored in SQLite (`backend/app/db.py`), auto-created with seed data on startup.

**AI sidebar**: `POST /api/ai/board` sends the current board JSON + conversation history to OpenRouter (model `openai/gpt-oss-120b`). The backend enforces read-only: any AI response containing a `boardUpdate` key is rejected with 400. Requires `OPENROUTER_API_KEY` in root `.env`. Expected AI response shape (defined in `docs/ai-schema.md`):
```json
{ "response": "string", "insights": { "summary": "...", "risk": "..." } }
```

## Frontend structure

- `src/app/page.tsx` — main board page: auth check, board load, persist-on-change, logout
- `src/app/login/page.tsx` — login form
- `src/components/kanban/` — `Board`, `Column`, `Card`, `NewCardForm` (drag-and-drop via `@dnd-kit`)
- `src/components/ai/ChatSidebar.tsx` — read-only AI chat panel
- `src/lib/kanban/reducer.ts` — all board mutations as a pure reducer (`hydrateBoard`, `renameColumn`, `addCard`, `deleteCard`, `moveCard`)
- `src/lib/kanban/types.ts` — `BoardState`, `Card`, `Column`, `MoveCardPayload`, `AddCardPayload`
- `src/lib/kanban/seed.ts` — creates initial board state when no server data is available

## Backend structure

- `backend/app/main.py` — all FastAPI routes and request/response models
- `backend/app/db.py` — SQLite initialization, board read/write for a username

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

- MVP scope only: one board per user, fixed column count (columns are renameable), no multi-user support.
- Backend business logic changes require backend unit tests. AI endpoint must never apply board mutations.
- Review `docs/PLAN.md` before implementation changes.

## Engineering principles

- Keep solutions simple; no over-engineering, no unnecessary defensive code.
- Prove root cause before applying fixes — don't guess and patch.
- Ship only requested MVP scope; resist scope creep.
