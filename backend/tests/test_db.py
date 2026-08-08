from backend.app import db


def test_initialize_database_seeds_default_user_and_board(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "seed.db")
    db.initialize_database()

    user = db.get_user_by_username("user")
    assert user is not None
    assert user["username"] == "user"

    board = db.get_board_for_username("user")
    assert board is not None
    assert board["columnOrder"] == ["backlog", "ready", "inProgress", "review", "done"]
    assert "card-1" in board["cards"]


def test_initialize_database_is_idempotent(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "seed.db")
    db.initialize_database()
    db.initialize_database()

    board = db.get_board_for_username("user")
    assert board is not None
    assert len(board["cards"]) == 5


def test_create_user_returns_new_user_id(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "users.db")
    db.initialize_database()

    user_id = db.create_user("alice", "hashed-value")
    assert isinstance(user_id, int)
    assert db.get_username_by_id(user_id) == "alice"


def test_create_user_rejects_duplicate_username(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "users.db")
    db.initialize_database()

    first_id = db.create_user("alice", "hashed-value")
    assert first_id is not None

    duplicate_id = db.create_user("alice", "different-hash")
    assert duplicate_id is None


def test_create_user_gets_own_blank_default_board(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "users.db")
    db.initialize_database()

    db.create_user("alice", "hashed-value")
    board = db.get_board_for_username("alice")
    assert board is not None
    assert board["columnOrder"] == ["backlog", "ready", "inProgress", "review", "done"]
    assert board["cards"] == {}


def test_two_users_get_independent_boards_with_shared_column_ids(tmp_path, monkeypatch) -> None:
    # Regression test: board_columns/cards used to key on a bare TEXT id, so a
    # second user's default "backlog"/"ready"/... columns collided with the
    # first user's row and registration would fail outright.
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "users.db")
    db.initialize_database()

    db.create_user("alice", "hash-a")
    db.create_user("bob", "hash-b")

    db.save_board_for_username(
        "alice",
        {
            "columnOrder": ["backlog"],
            "columns": {"backlog": {"id": "backlog", "title": "Backlog", "cardIds": ["card-1"]}},
            "cards": {"card-1": {"id": "card-1", "title": "Alice's card", "details": ""}},
        },
    )

    alice_board = db.get_board_for_username("alice")
    bob_board = db.get_board_for_username("bob")
    assert alice_board is not None
    assert bob_board is not None
    assert alice_board["cards"]["card-1"]["title"] == "Alice's card"
    assert bob_board["cards"] == {}
