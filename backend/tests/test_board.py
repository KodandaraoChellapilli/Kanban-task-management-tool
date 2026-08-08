from fastapi.testclient import TestClient

from .conftest import login, register

BASELINE_BOARD = {
    "columnOrder": ["backlog", "ready"],
    "columns": {
        "backlog": {"id": "backlog", "title": "Backlog", "cardIds": ["card-1"]},
        "ready": {"id": "ready", "title": "Ready", "cardIds": []},
    },
    "cards": {
        "card-1": {"id": "card-1", "title": "Do a thing", "details": "Details here."},
    },
}


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_get_board_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/board/me")
    assert response.status_code == 401


def test_get_board_rejects_unknown_user_id(client: TestClient) -> None:
    login(client)
    response = client.get("/api/board/someone-else")
    assert response.status_code == 401


def test_get_board_returns_seeded_data(client: TestClient) -> None:
    login(client)
    response = client.get("/api/board/me")
    assert response.status_code == 200
    body = response.json()
    assert body["columnOrder"] == ["backlog", "ready", "inProgress", "review", "done"]
    assert "card-1" in body["cards"]


def test_save_board_round_trips(client: TestClient) -> None:
    login(client)
    save_response = client.post("/api/board/me", json=BASELINE_BOARD)
    assert save_response.status_code == 200

    get_response = client.get("/api/board/me")
    assert get_response.status_code == 200
    assert get_response.json() == BASELINE_BOARD


def test_save_board_rejects_mismatched_column_keys(client: TestClient) -> None:
    login(client)
    bad_board = {
        "columnOrder": ["backlog"],
        "columns": {
            "backlog": {"id": "backlog", "title": "Backlog", "cardIds": []},
            "extra": {"id": "extra", "title": "Extra", "cardIds": []},
        },
        "cards": {},
    }
    response = client.post("/api/board/me", json=bad_board)
    assert response.status_code == 400


def test_save_board_rejects_card_in_two_columns(client: TestClient) -> None:
    login(client)
    bad_board = {
        "columnOrder": ["backlog", "ready"],
        "columns": {
            "backlog": {"id": "backlog", "title": "Backlog", "cardIds": ["card-1"]},
            "ready": {"id": "ready", "title": "Ready", "cardIds": ["card-1"]},
        },
        "cards": {"card-1": {"id": "card-1", "title": "Dup", "details": "x"}},
    }
    response = client.post("/api/board/me", json=bad_board)
    assert response.status_code == 400


def test_save_board_rejects_blank_card_title(client: TestClient) -> None:
    login(client)
    bad_board = {
        "columnOrder": ["backlog"],
        "columns": {"backlog": {"id": "backlog", "title": "Backlog", "cardIds": ["card-1"]}},
        "cards": {"card-1": {"id": "card-1", "title": "   ", "details": "x"}},
    }
    response = client.post("/api/board/me", json=bad_board)
    assert response.status_code == 400


def test_a_second_users_board_is_independent_and_inaccessible_to_the_first(client: TestClient) -> None:
    login(client)
    client.post("/api/board/me", json=BASELINE_BOARD)
    client.post("/api/logout")

    register(client, "carol", "carol-password")
    carol_board = client.get("/api/board/me").json()
    assert carol_board["cards"] == {}
    assert carol_board != BASELINE_BOARD
