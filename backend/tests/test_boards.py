from fastapi.testclient import TestClient

from .conftest import default_board_id, login, register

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


# --- list ---------------------------------------------------------------


def test_list_boards_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/boards")
    assert response.status_code == 401


def test_list_boards_returns_the_seeded_board(client: TestClient) -> None:
    login(client)
    response = client.get("/api/boards")
    assert response.status_code == 200
    boards = response.json()
    assert len(boards) == 1
    assert boards[0]["name"] == "Main Board"
    assert "id" in boards[0]
    assert "createdAt" in boards[0]
    assert "updatedAt" in boards[0]


# --- create ---------------------------------------------------------------


def test_create_board_requires_authentication(client: TestClient) -> None:
    response = client.post("/api/boards", json={"name": "New board"})
    assert response.status_code == 401


def test_create_board_adds_to_the_list(client: TestClient) -> None:
    login(client)
    response = client.post("/api/boards", json={"name": "Second board"})
    assert response.status_code == 201
    assert response.json()["name"] == "Second board"

    boards = client.get("/api/boards").json()
    assert len(boards) == 2
    assert {board["name"] for board in boards} == {"Main Board", "Second board"}


def test_create_board_rejects_blank_name(client: TestClient) -> None:
    login(client)
    response = client.post("/api/boards", json={"name": "   "})
    assert response.status_code == 400


def test_new_board_starts_with_default_columns_and_no_cards(client: TestClient) -> None:
    login(client)
    created = client.post("/api/boards", json={"name": "Second board"}).json()
    board = client.get(f"/api/boards/{created['id']}").json()
    assert board["columnOrder"] == ["backlog", "ready", "inProgress", "review", "done"]
    assert board["cards"] == {}


# --- get / save content ---------------------------------------------------


def test_get_board_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/boards/1")
    assert response.status_code == 401


def test_get_board_rejects_unknown_board_id(client: TestClient) -> None:
    login(client)
    response = client.get("/api/boards/999999")
    assert response.status_code == 404


def test_get_board_returns_seeded_data(client: TestClient) -> None:
    login(client)
    board_id = default_board_id(client)
    response = client.get(f"/api/boards/{board_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["columnOrder"] == ["backlog", "ready", "inProgress", "review", "done"]
    assert "card-1" in body["cards"]


def test_save_board_round_trips(client: TestClient) -> None:
    login(client)
    board_id = default_board_id(client)
    save_response = client.post(f"/api/boards/{board_id}", json=BASELINE_BOARD)
    assert save_response.status_code == 200

    get_response = client.get(f"/api/boards/{board_id}")
    assert get_response.status_code == 200
    assert get_response.json() == BASELINE_BOARD


def test_save_board_updates_the_updated_at_timestamp(client: TestClient) -> None:
    login(client)
    board_id = default_board_id(client)
    before = client.get("/api/boards").json()[0]["updatedAt"]

    client.post(f"/api/boards/{board_id}", json=BASELINE_BOARD)

    after = client.get("/api/boards").json()[0]["updatedAt"]
    assert after >= before


def test_save_board_rejects_mismatched_column_keys(client: TestClient) -> None:
    login(client)
    board_id = default_board_id(client)
    bad_board = {
        "columnOrder": ["backlog"],
        "columns": {
            "backlog": {"id": "backlog", "title": "Backlog", "cardIds": []},
            "extra": {"id": "extra", "title": "Extra", "cardIds": []},
        },
        "cards": {},
    }
    response = client.post(f"/api/boards/{board_id}", json=bad_board)
    assert response.status_code == 400


def test_save_board_rejects_card_in_two_columns(client: TestClient) -> None:
    login(client)
    board_id = default_board_id(client)
    bad_board = {
        "columnOrder": ["backlog", "ready"],
        "columns": {
            "backlog": {"id": "backlog", "title": "Backlog", "cardIds": ["card-1"]},
            "ready": {"id": "ready", "title": "Ready", "cardIds": ["card-1"]},
        },
        "cards": {"card-1": {"id": "card-1", "title": "Dup", "details": "x"}},
    }
    response = client.post(f"/api/boards/{board_id}", json=bad_board)
    assert response.status_code == 400


def test_save_board_rejects_blank_card_title(client: TestClient) -> None:
    login(client)
    board_id = default_board_id(client)
    bad_board = {
        "columnOrder": ["backlog"],
        "columns": {"backlog": {"id": "backlog", "title": "Backlog", "cardIds": ["card-1"]}},
        "cards": {"card-1": {"id": "card-1", "title": "   ", "details": "x"}},
    }
    response = client.post(f"/api/boards/{board_id}", json=bad_board)
    assert response.status_code == 400


def test_save_board_rejects_unknown_board_id(client: TestClient) -> None:
    login(client)
    response = client.post("/api/boards/999999", json=BASELINE_BOARD)
    assert response.status_code == 404


# --- rename -----------------------------------------------------------


def test_rename_board_requires_authentication(client: TestClient) -> None:
    response = client.patch("/api/boards/1", json={"name": "New name"})
    assert response.status_code == 401


def test_rename_board_updates_the_name(client: TestClient) -> None:
    login(client)
    board_id = default_board_id(client)
    response = client.patch(f"/api/boards/{board_id}", json={"name": "Renamed"})
    assert response.status_code == 200
    assert response.json()["name"] == "Renamed"

    boards = client.get("/api/boards").json()
    assert boards[0]["name"] == "Renamed"


def test_rename_board_rejects_blank_name(client: TestClient) -> None:
    login(client)
    board_id = default_board_id(client)
    response = client.patch(f"/api/boards/{board_id}", json={"name": "  "})
    assert response.status_code == 400


# --- delete -----------------------------------------------------------


def test_delete_board_requires_authentication(client: TestClient) -> None:
    response = client.delete("/api/boards/1")
    assert response.status_code == 401


def test_delete_board_removes_it_from_the_list(client: TestClient) -> None:
    login(client)
    second_board = client.post("/api/boards", json={"name": "Second board"}).json()

    response = client.delete(f"/api/boards/{second_board['id']}")
    assert response.status_code == 200

    boards = client.get("/api/boards").json()
    assert len(boards) == 1
    assert client.get(f"/api/boards/{second_board['id']}").status_code == 404


def test_delete_board_rejects_unknown_board_id(client: TestClient) -> None:
    login(client)
    response = client.delete("/api/boards/999999")
    assert response.status_code == 404


# --- cross-user isolation -----------------------------------------------


def test_a_second_users_board_is_independent_and_inaccessible_to_the_first(client: TestClient) -> None:
    login(client)
    board_id = default_board_id(client)
    client.post(f"/api/boards/{board_id}", json=BASELINE_BOARD)
    client.post("/api/logout")

    register(client, "carol", "carol-password")
    carol_board_id = default_board_id(client)
    carol_board = client.get(f"/api/boards/{carol_board_id}").json()
    assert carol_board["cards"] == {}
    assert carol_board != BASELINE_BOARD


def test_a_user_cannot_read_write_rename_or_delete_another_users_board(client: TestClient) -> None:
    login(client)
    user_board_id = default_board_id(client)
    client.post("/api/logout")

    register(client, "carol", "carol-password")

    assert client.get(f"/api/boards/{user_board_id}").status_code == 404
    assert client.post(f"/api/boards/{user_board_id}", json=BASELINE_BOARD).status_code == 404
    assert client.patch(f"/api/boards/{user_board_id}", json={"name": "Hijacked"}).status_code == 404
    assert client.delete(f"/api/boards/{user_board_id}").status_code == 404
