# Kanban Task Management Tool

A single-board Kanban app with drag-and-drop cards and an AI chat sidebar that can create, edit and move cards. The Next.js front end is built to static files and served by a FastAPI backend, all in one Docker container.

![Next.js](https://img.shields.io/badge/Next.js-000000?logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

## Features

- Sign in, then one Kanban board with five columns: Backlog, Ready, In Progress, Review, Done. Columns can be renamed.
- Create, edit, delete and drag-and-drop cards.
- AI sidebar chat that proposes board changes through OpenRouter (default model `openai/gpt-oss-120b`), which are applied to the board.
- Board state saved per user in a local SQLite database, created automatically.

## Architecture

```mermaid
flowchart LR
  B[Browser: Next.js static build] -->|REST| API[FastAPI]
  API --> DB[(SQLite)]
  API -->|AI chat| OR[OpenRouter API]
  API -->|serves static files| B
```

API routes: `/api/health`, `/api/login`, `/api/logout`, `/api/me`, `GET` and `POST /api/board/{user_id}`, `/api/ai/test`, `/api/ai/board` and `/api/ai/board/apply`.

## Run it

```bash
npm run install:all
echo "OPENROUTER_API_KEY=your-key" > .env     # needed only for the AI sidebar
npm run docker:start                          # http://localhost:8000
npm run docker:stop
```

Start and stop scripts for Windows, macOS and Linux are in `scripts/`.

## Testing

```bash
npm run test:unit    # Vitest: board reducer and seed data
npm run test:e2e     # Playwright: board interactions
npm run lint && npm run typecheck
```

## Limitations

- Sign-in uses **hardcoded demo credentials** (`user` / `password`) and one board per user. This is an MVP, not for real data or deployment.
- The AI features need an OpenRouter API key.
- Design notes and the AI schema are in `docs/`.
