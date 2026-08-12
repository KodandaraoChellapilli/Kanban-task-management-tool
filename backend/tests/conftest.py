from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from backend.app import db, main


@pytest.fixture()
def client(tmp_path, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    with TestClient(main.app) as test_client:
        yield test_client


def login(client: TestClient, username: str = "user", password: str = "password"):
    return client.post("/api/login", json={"username": username, "password": password})


def register(client: TestClient, username: str, password: str):
    return client.post("/api/register", json={"username": username, "password": password})


def default_board_id(client: TestClient) -> int:
    """Returns the id of the signed-in user's first (auto-created) board."""
    boards = client.get("/api/boards").json()
    return boards[0]["id"]
