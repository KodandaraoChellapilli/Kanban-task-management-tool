# Frontend agent guidance — Next.js + app directory

This file documents the frontend codebase and provides conventions for agents and engineers working on the UI.

Overview

- **Stack**: Next.js (app router), React 19, TypeScript
- **Purpose**: Single-page Kanban UI for the Project Management MVP. The frontend is built as static output and served by the FastAPI backend.

Key directories

- `src/app` — top-level Next.js routes and layout (`layout.tsx`, global CSS).
- `src/components/kanban` — core UI: `Board.tsx`, `Column.tsx`, `Card.tsx`, `NewCardForm.tsx`.
- `src/lib/kanban` — business logic and pure functions, including `reducer.ts`, `seed.ts`, and unit tests.

How to run (local)

- Install dependencies at the workspace root or in this package: `npm install` or `pnpm install`.
- Start dev server: `npm run dev` (from `frontend/`).
- Build: `npm run build` then `npm run start` to serve the static app.
- Static export build artifacts are generated in `frontend/out` and copied into `backend/static` in Docker builds.

Testing

- Unit tests: `npm run test:unit` runs `vitest`.
- E2E tests: `npm run test:e2e` uses Playwright.
- Coverage: the project requires a minimum of **80%** coverage across statements, branches, functions, and lines. The test runner is configured to produce `text` and `html` reports under `frontend/coverage`.

Agent rules

- Do not alter app-wide styling or color variables without explicit approval. Follow the color scheme defined in the root `AGENTS.md`.
- Keep components pure where possible. Put mutation logic in `src/lib/kanban/reducer.ts` so it can be unit tested.
- Tests must be added for any changed business logic. UI-only cosmetic changes should include at least one snapshot or DOM test where practical.

Developer checklist before PR

- Run `npm run test:unit -- --coverage` and ensure local coverage meets 80%.
- Run `npm run lint` and `npm run typecheck`.
- Ensure Playwright tests pass for any end-to-end behavior changes.

If you need to change test coverage thresholds, update `vitest.config.ts` and coordinate with the maintainers.
