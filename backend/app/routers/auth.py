from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from ..config import SESSION_COOKIE_NAME
from ..db import create_user, get_user_by_username
from ..schemas import LoginPayload, RegisterPayload
from ..security import hash_password, verify_password
from ..session import create_session, destroy_session, get_authenticated_username

router = APIRouter()

MIN_PASSWORD_LENGTH = 8


def _set_session_cookie(response: JSONResponse, user_id: int) -> None:
    token = create_session(user_id)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        path="/",
    )


@router.post("/api/register")
def register(payload: RegisterPayload) -> JSONResponse:
    username = payload.username.strip()
    if not username:
        return JSONResponse({"error": "Username cannot be empty"}, status_code=400)
    if len(payload.password) < MIN_PASSWORD_LENGTH:
        return JSONResponse(
            {"error": f"Password must be at least {MIN_PASSWORD_LENGTH} characters"},
            status_code=400,
        )

    user_id = create_user(username, hash_password(payload.password))
    if user_id is None:
        return JSONResponse({"error": "Username is already taken"}, status_code=409)

    response = JSONResponse({"ok": True, "username": username})
    _set_session_cookie(response, user_id)
    return response


@router.post("/api/login")
def login(payload: LoginPayload) -> JSONResponse:
    user = get_user_by_username(payload.username.strip())
    if user is None or not verify_password(payload.password, user["password_hash"]):
        return JSONResponse({"error": "Invalid credentials"}, status_code=401)

    response = JSONResponse({"ok": True})
    _set_session_cookie(response, user["id"])
    return response


@router.post("/api/logout")
def logout(request: Request) -> JSONResponse:
    destroy_session(request.cookies.get(SESSION_COOKIE_NAME))
    response = JSONResponse({"ok": True})
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return response


@router.get("/api/me")
def me(request: Request) -> JSONResponse:
    username = get_authenticated_username(request)
    if username is None:
        return JSONResponse({"authenticated": False}, status_code=401)
    return JSONResponse({"authenticated": True, "username": username})
