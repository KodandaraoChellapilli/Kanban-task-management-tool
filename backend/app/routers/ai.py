import json

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from ..config import OPENROUTER_MODEL
from ..db import get_board_for_username
from ..openrouter_client import extract_openrouter_content, request_openrouter_messages
from ..schemas import AiBoardRequestPayload, AiStructuredOutput, AiTestPayload
from ..session import get_authenticated_username, is_authenticated

router = APIRouter()


@router.post("/api/ai/test")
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


@router.post("/api/ai/board")
def ai_board(request: Request, payload: AiBoardRequestPayload) -> JSONResponse:
    username = get_authenticated_username(request)
    if username is None:
        return JSONResponse({"error": "Unauthorized"}, status_code=401)

    question = payload.question.strip()
    if not question:
        return JSONResponse({"error": "Question cannot be empty"}, status_code=400)

    board = get_board_for_username(username)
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
        '{"response":"string","insights":{}}'
        " Do not modify the board. Do not return board updates or board state changes. "
        "Use the currentBoard only to analyze status, risk, workload, and summaries."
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

    if "boardUpdate" in parsed:
        return JSONResponse(
            {"error": "AI response must not include board updates. The assistant is read-only."},
            status_code=400,
        )

    try:
        structured = AiStructuredOutput.model_validate(parsed)
    except Exception as error:
        return JSONResponse({"error": f"Structured output validation failed: {error}"}, status_code=502)

    return JSONResponse(
        {
            "model": response_data.get("model", OPENROUTER_MODEL),
            "response": structured.response,
            "insights": structured.insights,
        }
    )
