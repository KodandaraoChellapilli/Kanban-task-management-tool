import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .db import get_board_for_username, initialize_database, save_board_for_username

STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
SESSION_COOKIE_NAME = "pm_session"
SESSION_COOKIE_VALUE = "user-session"
VALID_USERNAME = "user"
VALID_PASSWORD = "password"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = "openai/gpt-oss-120b"

app = FastAPI(title="Project Management MVP Backend")


@app.on_event("startup")
def startup() -> None:
    initialize_database()


@app.get("/api/health")
def healthcheck() -> JSONResponse:
    return JSONResponse({"status": "ok"})


class LoginPayload(BaseModel):
    username: str
    password: str


class BoardCardPayload(BaseModel):
    id: str
    title: str
    details: str


class BoardColumnPayload(BaseModel):
    id: str
    title: str
    cardIds: list[str]


class BoardPayload(BaseModel):
    columnOrder: list[str]
    columns: dict[str, BoardColumnPayload]
    cards: dict[str, BoardCardPayload]


class AiTestPayload(BaseModel):
    prompt: str


class AiChatMessagePayload(BaseModel):
    role: str
    content: str


class AiBoardRequestPayload(BaseModel):
    question: str
    history: list[AiChatMessagePayload] = Field(default_factory=list)


class AiStructuredOutput(BaseModel):
    response: str
    boardUpdate: BoardPayload | None = None


class AiBoardApplyPayload(BaseModel):
    boardUpdate: BoardPayload


def is_authenticated(request: Request) -> bool:
    return request.cookies.get(SESSION_COOKIE_NAME) == SESSION_COOKIE_VALUE


def resolve_authorized_username(request: Request, user_id: str) -> str | None:
    if not is_authenticated(request):
        return None

    if user_id not in ("me", VALID_USERNAME):
        return None

    return VALID_USERNAME


def validate_board_payload(payload: BoardPayload) -> str | None:
    if not payload.columnOrder:
        return "columnOrder must include at least one column"

    column_ids = set(payload.columnOrder)
    if len(column_ids) != len(payload.columnOrder):
        return "columnOrder cannot contain duplicates"

    if column_ids != set(payload.columns.keys()):
        return "columnOrder and columns keys must match exactly"

    card_ids = set(payload.cards.keys())
    seen_cards: set[str] = set()
    for column_id in payload.columnOrder:
        column = payload.columns[column_id]
        if column.id != column_id:
            return "Column id must match its key"
        if not column.title.strip():
            return "Column title cannot be empty"
        for card_id in column.cardIds:
            if card_id not in card_ids:
                return f"Column references unknown card '{card_id}'"
            if card_id in seen_cards:
                return "Each card must appear in exactly one column"
            seen_cards.add(card_id)

    if seen_cards != card_ids:
        return "All cards must appear in a column cardIds list"

    for card_id, card in payload.cards.items():
        if card.id != card_id:
            return "Card id must match its key"
        if not card.title.strip():
            return "Card title cannot be empty"

    return None


def request_openrouter_messages(messages: list[dict[str, str]]) -> dict[str, Any]:
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    request_body = {
        "model": OPENROUTER_MODEL,
        "messages": messages,
    }
    request_data = json.dumps(request_body).encode("utf-8")
    request = urllib.request.Request(
        OPENROUTER_URL,
        data=request_data,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            response_body = response.read().decode("utf-8")
            return json.loads(response_body)
    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"OpenRouter HTTP {error.code}: {error_body}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"OpenRouter request failed: {error.reason}") from error


def extract_openrouter_content(response_data: dict[str, Any]) -> str:
    choices = response_data.get("choices", [])
    first_choice = choices[0] if choices else {}
    message = first_choice.get("message", {}) if isinstance(first_choice, dict) else {}
    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        text_parts: list[str] = []
        for part in content:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                text_parts.append(part["text"])
        return "\n".join(text_parts).strip()
    return ""


@app.post("/api/login")
def login(payload: LoginPayload) -> JSONResponse:
    if payload.username != VALID_USERNAME or payload.password != VALID_PASSWORD:
        return JSONResponse({"error": "Invalid credentials"}, status_code=401)

    response = JSONResponse({"ok": True})
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=SESSION_COOKIE_VALUE,
        httponly=True,
        samesite="lax",
        path="/",
    )
    return response


@app.post("/api/logout")
def logout() -> JSONResponse:
    response = JSONResponse({"ok": True})
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return response


@app.get("/api/me")
def me(request: Request) -> JSONResponse:
    if not is_authenticated(request):
        return JSONResponse({"authenticated": False}, status_code=401)
    return JSONResponse({"authenticated": True, "username": VALID_USERNAME})


@app.get("/api/board/{user_id}")
def get_board(request: Request, user_id: str) -> JSONResponse:
    username = resolve_authorized_username(request, user_id)
    if username is None:
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    board = get_board_for_username(username)
    if board is None:
        return JSONResponse({"error": "Board not found"}, status_code=404)

    return JSONResponse(board)


@app.post("/api/board/{user_id}")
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


@app.post("/api/ai/test")
def ai_test(request: Request, payload: AiTestPayload) -> JSONResponse:
    if not is_authenticated(request):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    prompt = payload.prompt.strip()
    if not prompt:
        return JSONResponse({"error": "Prompt cannot be empty"}, status_code=400)

    try:
        response_data = request_openrouter_messages([{"role": "user", "content": prompt}])
    except RuntimeError as error:
        return JSONResponse({"error": str(error)}, status_code=502)

    content = extract_openrouter_content(response_data)

    return JSONResponse(
        {
            "model": response_data.get("model", OPENROUTER_MODEL),
            "response": content,
            "raw": response_data,
        }
    )


@app.post("/api/ai/board")
def ai_board(request: Request, payload: AiBoardRequestPayload) -> JSONResponse:
    if not is_authenticated(request):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    question = payload.question.strip()
    if not question:
        return JSONResponse({"error": "Question cannot be empty"}, status_code=400)

    board = get_board_for_username(VALID_USERNAME)
    if board is None:
        return JSONResponse({"error": "Board not found"}, status_code=404)

    history_messages: list[dict[str, str]] = []
    for item in payload.history:
        role = item.role.strip().lower()
        if role not in ("user", "assistant"):
            continue
        content = item.content.strip()
        if not content:
            continue
        history_messages.append({"role": role, "content": content})

    system_prompt = (
        "You are a project management assistant. "
        "Return ONLY valid JSON with this exact shape: "
        '{"response":"string","boardUpdate":null|{"columnOrder":[],"columns":{},"cards":{}}}. '
        "If no board change is needed, set boardUpdate to null. "
        "When providing boardUpdate, it must be a complete board state."
    )

    user_payload = {
        "question": question,
        "currentBoard": board,
    }
    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    messages.extend(history_messages)
    messages.append({"role": "user", "content": json.dumps(user_payload)})

    try:
        response_data = request_openrouter_messages(messages)
    except RuntimeError as error:
        return JSONResponse({"error": str(error)}, status_code=502)

    content = extract_openrouter_content(response_data)
    if not content:
        return JSONResponse({"error": "Model returned empty content"}, status_code=502)

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        return JSONResponse({"error": "Model returned non-JSON structured output"}, status_code=502)

    try:
        structured = AiStructuredOutput.model_validate(parsed)
    except Exception as error:
        return JSONResponse({"error": f"Structured output validation failed: {error}"}, status_code=502)

    proposed_update: dict[str, Any] | None = None
    if structured.boardUpdate is not None:
        validation_error = validate_board_payload(structured.boardUpdate)
        if validation_error:
            return JSONResponse({"error": f"Rejected board update: {validation_error}"}, status_code=400)
        proposed_update = structured.boardUpdate.model_dump()

    next_board = get_board_for_username(VALID_USERNAME)
    return JSONResponse(
        {
            "model": response_data.get("model", OPENROUTER_MODEL),
            "response": structured.response,
            "proposedBoardUpdate": proposed_update,
            "board": next_board,
        }
    )


@app.post("/api/ai/board/apply")
def ai_board_apply(request: Request, payload: AiBoardApplyPayload) -> JSONResponse:
    if not is_authenticated(request):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    validation_error = validate_board_payload(payload.boardUpdate)
    if validation_error:
        return JSONResponse({"error": f"Rejected board update: {validation_error}"}, status_code=400)

    saved = save_board_for_username(VALID_USERNAME, payload.boardUpdate.model_dump())
    if not saved:
        return JSONResponse({"error": "Board not found"}, status_code=404)

    board = get_board_for_username(VALID_USERNAME)
    return JSONResponse({"ok": True, "board": board})


@app.get("/")
def root(request: Request):
    if not is_authenticated(request):
        return RedirectResponse(url="/login", status_code=307)
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return JSONResponse({"message": "Frontend static build not found"}, status_code=503)


@app.get("/login")
@app.get("/login/")
def login_page():
    login_path = STATIC_DIR / "login.html"
    if login_path.exists():
        return FileResponse(login_path)
    return JSONResponse({"message": "Login page not available"}, status_code=503)


if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
