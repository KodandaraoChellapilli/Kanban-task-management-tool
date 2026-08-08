from fastapi.testclient import TestClient

from backend.app.routers import ai as ai_router

from .conftest import login


def test_ai_board_requires_authentication(client: TestClient) -> None:
    response = client.post("/api/ai/board", json={"question": "What's next?"})
    assert response.status_code == 401


def test_ai_board_rejects_empty_question(client: TestClient) -> None:
    login(client)
    response = client.post("/api/ai/board", json={"question": "   "})
    assert response.status_code == 400


def test_ai_board_returns_structured_response(client: TestClient, monkeypatch) -> None:
    login(client)

    def fake_request(messages: list[dict[str, str]]) -> dict:
        return {
            "model": "openai/gpt-oss-120b",
            "choices": [
                {
                    "message": {
                        "content": '{"response": "All good.", "insights": {"summary": "On track"}}',
                    }
                }
            ],
        }

    monkeypatch.setattr(ai_router, "request_openrouter_messages", fake_request)

    response = client.post("/api/ai/board", json={"question": "How is it going?"})
    assert response.status_code == 200
    body = response.json()
    assert body["response"] == "All good."
    assert body["insights"] == {"summary": "On track"}


def test_ai_board_rejects_board_update_attempts(client: TestClient, monkeypatch) -> None:
    login(client)

    def fake_request(messages: list[dict[str, str]]) -> dict:
        return {
            "choices": [
                {
                    "message": {
                        "content": '{"response": "Moved it.", "boardUpdate": {"cards": {}}}',
                    }
                }
            ],
        }

    monkeypatch.setattr(ai_router, "request_openrouter_messages", fake_request)

    response = client.post("/api/ai/board", json={"question": "Move the top card"})
    assert response.status_code == 400
    assert "read-only" in response.json()["error"]
