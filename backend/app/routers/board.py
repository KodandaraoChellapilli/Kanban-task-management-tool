from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from ..board_validation import validate_board_payload
from ..db import get_board_for_username, save_board_for_username
from ..schemas import BoardPayload
from ..session import resolve_authorized_username

router = APIRouter()


@router.get("/api/board/{user_id}")
def get_board(request: Request, user_id: str) -> JSONResponse:
    username = resolve_authorized_username(request, user_id)
    if username is None:
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    board = get_board_for_username(username)
    if board is None:
        return JSONResponse({"error": "Board not found"}, status_code=404)

    return JSONResponse(board)


@router.post("/api/board/{user_id}")
def save_board(request: Request, user_id: str, payload: BoardPayload) -> JSONResponse:
    username = resolve_authorized_username(request, user_id)
    if username is None:
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    validation_error = validate_board_payload(payload)
    if validation_error:
        return JSONResponse({"error": validation_error}, status_code=400)

    board_data: dict[str, Any] = payload.model_dump()
    saved = save_board_for_username(username, board_data)
    if not saved:
        return JSONResponse({"error": "Board not found"}, status_code=404)

    return JSONResponse({"ok": True})
