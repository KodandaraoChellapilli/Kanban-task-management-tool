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

Deployment & CI

- [ ] Add CI job to run linters, type checks, unit tests with coverage, and Playwright tests (optional on PRs).
- [ ] Enforce 80% unit coverage as a gate in CI.

User sign-off

- After the plan and checklist are satisfactory, the user must reply with explicit approval to begin implementation.
```
