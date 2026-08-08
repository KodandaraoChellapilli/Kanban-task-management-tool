```markdown
High Level Steps for Project — Detailed Plan

This plan breaks the project into discrete, testable tasks. Each part includes a checklist, tests, and success criteria. Implementation begins only after the user reviews and approves this plan.

Part 1: Plan (this document)

- [ ] Break each part below into substeps (this checklist).
- [ ] Add tests & success criteria for each substep.
- [ ] Confirm the CI approach and coverage gates (80% unit coverage target).
- [ ] Obtain explicit user approval to start implementation.

Success criteria: This document contains actionable checklists for Parts 2–10 and the user has approved the plan.

Part 2: Scaffolding (backend & Docker)

- [x] Create a minimal FastAPI app under `backend/` with a root `/` route that returns static files.
- [x] Add start/stop helper scripts in `scripts/` (Windows, macOS, Linux) that run the containerized app.
- [x] Add a `Dockerfile` and `docker-compose.yml` (optional) for local development.
- [x] Provide a smoke endpoint `/api/health` returning `{status: "ok"}`.

Tests

- Unit: backend route functions mocked — assert correct responses.
- Integration: start backend locally and request `/api/health`.

Success criteria: `docker build` produces an image; running the container responds to `/api/health` with 200 and expected body.

Part 3: Add Frontend

- [x] Configure the frontend to produce a static build (`next build` + `next export` or `next build` and serve from backend`).
- [x] Add backend static serving for the built frontend at `/`.
- [ ] Add unit tests for frontend business logic (lib functions, reducers).

Tests

- Unit: run vitest and ensure all frontend pure functions are covered by tests.
- Integration: request the frontend root page from the running backend container and confirm Kanban HTML exists.

Success criteria: Static build served by backend renders the Kanban shell and unit tests pass locally.

Part 4: Fake User Sign-In Experience

- [x] Implement simple auth on the frontend: login form that posts to `/api/login`.
- [x] Implement `/api/login` backend route validating hardcoded credentials (`user` / `password`) and returning a session cookie or JWT (simple cookie OK).
- [x] Protect Kanban route to require login; implement logout route.

Tests

- Unit: auth route validations.
- Integration/E2E: Playwright test that logs in, visits Kanban, and logs out.

Success criteria: Unauthenticated request to `/` redirects to login; after login user sees the Kanban board.

Part 5: Database Modeling

- [x] Propose JSON schema for users, boards, columns, and cards; store as `docs/schema.json`.
- [x] Implement DB initialization logic to create SQLite DB and seed with sample data if absent.

Tests

- Unit: validate schema using example JSON fixtures.
- Integration: backend reads seeded board for the demo user.

Success criteria: DB created on first run; seeded board available via API.

Part 6: Backend API

- [x] Implement routes: `GET /api/board/:userId`, `POST /api/board/:userId` (update), and minimal CRUD for cards if required.
- [x] Add input validation and minimal error handling.

Tests

- Unit tests for route handlers and DB access abstractions.
- Integration tests exercising the full read/update cycle.

Success criteria: API returns board JSON; updates persist to SQLite and can be read back.

Part 7: Frontend + Backend Integration

- [x] Wire frontend data layer to backend API (fetch + optimistic UI updates using existing reducer).
- [x] Ensure authenticated requests include session cookie.

Tests

- E2E: full flow — login, load board, create/move/edit a card, refresh and verify persistence.

Success criteria: Actions in the UI persist and rehydrate after reload.

Part 8: AI Connectivity

- [x] Add backend integration to OpenRouter (use `OPENROUTER_API_KEY` from `.env`).
- [x] Implement a simple `POST /api/ai/test` route that sends a basic prompt and returns the model response.

Tests

- Integration: mock OpenRouter responses to verify backend handling.

Success criteria: `POST /api/ai/test` returns expected model output shape; a simple "2+2" prompt returns expected result when connected to a real key.

Part 9: Structured AI Read-Only Insights

- [x] Define a Structured Output schema (response + optional insights object) and document it in `docs/ai-schema.md`.
- [x] Implement AI wrapper that sends board JSON, question, and conversation history and validates the Structured Output.
- [x] Ensure the AI endpoint never applies board updates or modifies the database.

Tests

- Unit: Structured Output parsing and validation.
- Integration: mocked AI responses that include valid and invalid structured payloads; verify safe handling.

Success criteria: The AI endpoint returns only read-only analysis and insights; any attempt to return board updates is rejected.

Part 10: AI Sidebar UI

- [x] Implement a chat sidebar component in the frontend that sends messages to the backend AI endpoint and renders responses.
- [x] Ensure the sidebar displays only read-only insights and does not offer any board update or apply actions.

Tests

- E2E: Playwright script that opens the sidebar, sends a request, and confirms the UI displays read-only AI insights.

Success criteria: Sidebar communicates with backend and only renders read-only analysis; no board updates are applied.

Scope expansion (approved by user, 2026-08-06)

Parts 1–10 above delivered the original single-user, single-board MVP. The user has since
approved expanding scope to a multi-user, multi-board project management application.
Parts 11–14 below are the active checklist for that work. Update this checklist as each
substep lands; keep `AGENTS.md` and `CLAUDE.md` in sync with the real architecture as it
changes, not just at the end.

Part 11: Real User Accounts

- [x] Add a `users` table to SQLite (`id`, `username` unique, `password_hash`, `created_at`).
- [x] Hash passwords with a per-user random salt (stdlib `hashlib.pbkdf2_hmac`); never store plaintext.
- [x] Add `POST /api/register` (username + password); reject duplicate usernames with a clear error.
- [x] Update `POST /api/login` to verify against stored user records instead of hardcoded credentials.
- [x] Update session handling so the session cookie maps to a user id, not a fixed username.
- [x] Seed a default `user` / `password` account on first startup for local dev continuity.
- [x] Add a "Create account" form/link on the frontend login page.

Tests

- [x] Unit: password hashing round-trip, duplicate-username rejection, login success/failure for seeded and newly registered users (`backend/tests/test_security.py`, `test_auth.py`, `test_db.py`).
- [x] Integration: register → login → `GET /api/me` reflects the new user (`backend/tests/test_auth.py`).

Success criteria: multiple distinct users can register and log in independently; sessions are isolated per user; no plaintext passwords are ever stored or logged. Met — see `test_sessions_are_isolated_per_user` and `test_a_second_users_board_is_independent_and_inaccessible_to_the_first`.

Note: implementing this surfaced a latent schema bug — `board_columns`/`cards` keyed on a bare
`id` TEXT primary key, which collides the moment a second user's board seeds the same
`"backlog"/"ready"/...` column ids. Fixed by keying both tables on `(board_id, id)` instead;
covered by `test_two_users_get_independent_boards_with_shared_column_ids`. Also fixed
`backend/pyproject.toml` package discovery (`[tool.setuptools.packages.find]`), which broke
`pip install -e "backend[test]"` as soon as the gitignored `backend/data/` directory existed.

Part 12: Multiple Boards per User

- [ ] Add a `boards` table (`id`, `user_id` FK, `name`, `board_json`, `created_at`, `updated_at`), replacing the single JSON blob keyed by username.
- [ ] Add endpoints: `GET /api/boards` (list owned boards), `POST /api/boards` (create), `GET /api/boards/{board_id}`, `POST /api/boards/{board_id}` (update), `DELETE /api/boards/{board_id}`.
- [ ] Enforce ownership on every board endpoint — a user can only read/write their own boards (403/404 for others).
- [ ] Migrate existing single-board users so their current board becomes their first board under the new model.
- [ ] Frontend: board switcher UI (list, create, rename, delete) and state/routing to track the active board.

Tests

- Unit: board CRUD DB functions, ownership checks.
- Integration: a second user's attempt to read/write another user's board is rejected.
- E2E: create a second board, switch between boards, reload, and confirm each board kept its own independent state.

Success criteria: a signed-in user can create and manage multiple independent boards; board data never leaks across users.

Part 13: Card Metadata & Board Productivity Features

- [ ] Extend the card schema with optional `dueDate`, `priority` (`low` / `medium` / `high`), and `assignee` (free text) fields.
- [ ] Update the reducer and card forms (create/edit) to read and write the new fields.
- [ ] Add a client-side search/filter bar on the board (by text, priority, due date range).
- [ ] Surface priority/due date on the card face (e.g. a priority tag, due date text) without introducing new app-wide color variables.

Tests

- Unit: reducer changes for the new fields; filter/search pure functions.
- E2E: add a card with metadata, filter the board, and confirm the visible set narrows correctly.

Success criteria: cards carry optional metadata; search/filter narrows visible cards client-side without mutating board state.

Part 14: Testing, Coverage & CI Hardening

- [ ] Add backend unit tests for every new router/DB function introduced in Parts 11–13.
- [ ] Add frontend unit tests for every reducer/lib change introduced in Parts 11–13.
- [ ] Extend the Playwright E2E suite for registration, multi-board flows, and card metadata/filtering.
- [ ] Re-run `npm run test:unit -- --coverage` and confirm the 80% gate still holds after the new code.
- [ ] Stand up the CI job described in "Deployment & CI" below if not already present.

Success criteria: overall coverage remains ≥80%; all new business logic has direct unit test coverage; the full E2E suite passes locally.

Deployment & CI

- [ ] Add CI job to run linters, type checks, unit tests with coverage, and Playwright tests (optional on PRs).
- [ ] Enforce 80% unit coverage as a gate in CI.

User sign-off

- After the plan and checklist are satisfactory, the user must reply with explicit approval to begin implementation.
```
