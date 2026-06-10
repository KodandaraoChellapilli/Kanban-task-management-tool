# Backend agent guidance — FastAPI static host + API

## Purpose
- Own API endpoints and serve the built frontend from `/`.
- Keep backend minimal and MVP-scoped.

## Stack
- Python FastAPI application.
- Uvicorn ASGI server.
- SQLite for persistence (when data layer is added).

## Directory contract
- `backend/app/main.py`: app entrypoint and route registration.
- `backend/static/`: built frontend assets copied by Docker build.
- `backend/pyproject.toml`: backend dependency declarations.

## API conventions
- API routes must live under `/api/*`.
- Keep responses JSON for API endpoints.
- Include `/api/health` as a smoke check endpoint.
- Avoid feature expansion outside approved plan.

## Static serving conventions
- Backend serves frontend static assets at `/`.
- If static assets are unavailable during local debugging, API routes must still boot.

## Runtime conventions
- Docker-first from repository root.
- Root command path should remain the primary developer flow.
- Use `uv` in the Docker image for Python dependency installation.

## Testing expectations
- Add backend unit tests for route behavior when backend logic changes.
- Add integration checks for `/api/health` and API/static serving flow when deployment wiring changes.
