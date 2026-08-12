from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from ..board_validation import validate_board_payload
from ..db import create_board, delete_board, get_board, list_boards_for_username, rename_board, save_board
from ..schemas import BoardCreatePayload, BoardPayload, BoardRenamePayload
from ..session import get_authenticated_username

router = APIRouter()


@router.get("/api/boards")
def list_boards(request: Request) -> JSONResponse:
    username = get_authenticated_username(request)
    if username is None:
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    boards = list_boards_for_username(username)
    if boards is None:
        return JSONResponse({"error": "User not found"}, status_code=404)

    return JSONResponse(boards)


@router.post("/api/boards")
def create_board_route(request: Request, payload: BoardCreatePayload) -> JSONResponse:
    username = get_authenticated_username(request)
    if username is None:
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    name = payload.name.strip()
    if not name:
        return JSONResponse({"error": "Board name cannot be empty"}, status_code=400)

    board = create_board(username, name)
    if board is None:
        return JSONResponse({"error": "User not found"}, status_code=404)

    return JSONResponse(board, status_code=201)


@router.get("/api/boards/{board_id}")
def get_board_route(request: Request, board_id: int) -> JSONResponse:
    username = get_authenticated_username(request)
    if username is None:
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    board = get_board(username, board_id)
    if board is None:
        return JSONResponse({"error": "Board not found"}, status_code=404)

    return JSONResponse(board)


@router.post("/api/boards/{board_id}")
def save_board_route(request: Request, board_id: int, payload: BoardPayload) -> JSONResponse:
    username = get_authenticated_username(request)
    if username is None:
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    validation_error = validate_board_payload(payload)
    if validation_error:
        return JSONResponse({"error": validation_error}, status_code=400)

    board_data: dict[str, Any] = payload.model_dump()
    saved = save_board(username, board_id, board_data)
    if not saved:
        return JSONResponse({"error": "Board not found"}, status_code=404)

    return JSONResponse({"ok": True})


@router.patch("/api/boards/{board_id}")
def rename_board_route(request: Request, board_id: int, payload: BoardRenamePayload) -> JSONResponse:
    username = get_authenticated_username(request)
    if username is None:
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    name = payload.name.strip()
    if not name:
        return JSONResponse({"error": "Board name cannot be empty"}, status_code=400)

    board = rename_board(username, board_id, name)
    if board is None:
        return JSONResponse({"error": "Board not found"}, status_code=404)

    return JSONResponse(board)


@router.delete("/api/boards/{board_id}")
def delete_board_route(request: Request, board_id: int) -> JSONResponse:
    username = get_authenticated_username(request)
    if username is None:
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    deleted = delete_board(username, board_id)
    if not deleted:
        return JSONResponse({"error": "Board not found"}, status_code=404)

    return JSONResponse({"ok": True})
