import secrets

from fastapi import Request

from .config import SESSION_COOKIE_NAME
from .db import get_username_by_id

# In-memory session store: token -> user id. Sessions are process-local by
# design for this MVP's scope — restarting the backend invalidates every
# session and requires signing in again.
_SESSIONS: dict[str, int] = {}


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    _SESSIONS[token] = user_id
    return token


def destroy_session(token: str | None) -> None:
    if token is not None:
        _SESSIONS.pop(token, None)


def get_current_user_id(request: Request) -> int | None:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if token is None:
        return None
    return _SESSIONS.get(token)


def is_authenticated(request: Request) -> bool:
    return get_current_user_id(request) is not None


def get_authenticated_username(request: Request) -> str | None:
    user_id = get_current_user_id(request)
    if user_id is None:
        return None
    return get_username_by_id(user_id)


def resolve_authorized_username(request: Request, user_id: str) -> str | None:
    if user_id != "me":
        return None
    return get_authenticated_username(request)
