import sqlite3

from backend.app import db


def _seed_users_only(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "seed.db")
    db.initialize_database()


def test_initialize_database_seeds_default_user_and_board(tmp_path, monkeypatch) -> None:
    _seed_users_only(tmp_path, monkeypatch)

    user = db.get_user_by_username("user")
    assert user is not None
    assert user["username"] == "user"

    boards = db.list_boards_for_username("user")
    assert boards is not None
    assert len(boards) == 1
    assert boards[0]["name"] == db.DEFAULT_BOARD_NAME

    board = db.get_board("user", boards[0]["id"])
    assert board is not None
    assert board["columnOrder"] == ["backlog", "ready", "inProgress", "review", "done"]
    assert "card-1" in board["cards"]


def test_initialize_database_is_idempotent(tmp_path, monkeypatch) -> None:
    _seed_users_only(tmp_path, monkeypatch)
    db.initialize_database()

    boards = db.list_boards_for_username("user")
    assert boards is not None
    assert len(boards) == 1

    board = db.get_board("user", boards[0]["id"])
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
    boards = db.list_boards_for_username("alice")
    assert boards is not None
    assert len(boards) == 1

    board = db.get_board("alice", boards[0]["id"])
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

    alice_board_id = db.list_boards_for_username("alice")[0]["id"]
    bob_board_id = db.list_boards_for_username("bob")[0]["id"]

    db.save_board(
        "alice",
        alice_board_id,
        {
            "columnOrder": ["backlog"],
            "columns": {"backlog": {"id": "backlog", "title": "Backlog", "cardIds": ["card-1"]}},
            "cards": {"card-1": {"id": "card-1", "title": "Alice's card", "details": ""}},
        },
    )

    alice_board = db.get_board("alice", alice_board_id)
    bob_board = db.get_board("bob", bob_board_id)
    assert alice_board is not None
    assert bob_board is not None
    assert alice_board["cards"]["card-1"]["title"] == "Alice's card"
    assert bob_board["cards"] == {}


def test_list_boards_for_unknown_user_returns_none(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "users.db")
    db.initialize_database()

    assert db.list_boards_for_username("nobody") is None


def test_create_board_adds_a_second_independent_board(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "users.db")
    db.initialize_database()
    db.create_user("alice", "hash-a")

    first_board_id = db.list_boards_for_username("alice")[0]["id"]
    new_board = db.create_board("alice", "Marketing")
    assert new_board is not None
    assert new_board["name"] == "Marketing"
    assert new_board["id"] != first_board_id

    boards = db.list_boards_for_username("alice")
    assert [board["id"] for board in boards] == [first_board_id, new_board["id"]]

    db.save_board(
        "alice",
        new_board["id"],
        {
            "columnOrder": ["backlog"],
            "columns": {"backlog": {"id": "backlog", "title": "Backlog", "cardIds": ["card-1"]}},
            "cards": {"card-1": {"id": "card-1", "title": "Marketing task", "details": ""}},
        },
    )

    first_board_content = db.get_board("alice", first_board_id)
    second_board_content = db.get_board("alice", new_board["id"])
    assert first_board_content["cards"] == {}
    assert second_board_content["cards"]["card-1"]["title"] == "Marketing task"


def test_create_board_rejects_unknown_user(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "users.db")
    db.initialize_database()

    assert db.create_board("nobody", "Ghost board") is None


def test_rename_board_updates_name_and_rejects_other_users(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "users.db")
    db.initialize_database()
    db.create_user("alice", "hash-a")
    db.create_user("bob", "hash-b")
    board_id = db.list_boards_for_username("alice")[0]["id"]

    renamed = db.rename_board("alice", board_id, "Renamed")
    assert renamed is not None
    assert renamed["name"] == "Renamed"

    assert db.rename_board("bob", board_id, "Hijacked") is None
    assert db.get_board("alice", board_id) is not None
    boards = db.list_boards_for_username("alice")
    assert boards[0]["name"] == "Renamed"


def test_delete_board_removes_board_and_its_cards(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "users.db")
    db.initialize_database()
    db.create_user("alice", "hash-a")
    board_id = db.list_boards_for_username("alice")[0]["id"]

    assert db.delete_board("alice", board_id) is True
    assert db.get_board("alice", board_id) is None
    assert db.list_boards_for_username("alice") == []


def test_delete_board_rejects_other_users(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "users.db")
    db.initialize_database()
    db.create_user("alice", "hash-a")
    db.create_user("bob", "hash-b")
    board_id = db.list_boards_for_username("alice")[0]["id"]

    assert db.delete_board("bob", board_id) is False
    assert db.get_board("alice", board_id) is not None


def test_get_and_save_board_reject_unowned_board_id(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "users.db")
    db.initialize_database()
    db.create_user("alice", "hash-a")
    db.create_user("bob", "hash-b")
    alice_board_id = db.list_boards_for_username("alice")[0]["id"]

    assert db.get_board("bob", alice_board_id) is None
    saved = db.save_board(
        "bob",
        alice_board_id,
        {"columnOrder": [], "columns": {}, "cards": {}},
    )
    assert saved is False


def test_migrate_boards_table_preserves_existing_single_board_data(tmp_path, monkeypatch) -> None:
    # Simulate a pre-Part-12 database: `boards` has no timestamps and a
    # UNIQUE(user_id) constraint, one row per user.
    db_path = tmp_path / "legacy.db"
    monkeypatch.setattr(db, "DB_PATH", db_path)

    connection = sqlite3.connect(db_path)
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            CREATE TABLE users (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              username TEXT NOT NULL UNIQUE,
              password_hash TEXT NOT NULL,
              created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE boards (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id INTEGER NOT NULL UNIQUE,
              name TEXT NOT NULL,
              FOREIGN KEY (user_id) REFERENCES users (id)
            )
            """
        )
        cursor.execute(
            "CREATE TABLE board_columns (id TEXT NOT NULL, board_id INTEGER NOT NULL, title TEXT NOT NULL, "
            "position INTEGER NOT NULL, PRIMARY KEY (board_id, id))"
        )
        cursor.execute(
            "CREATE TABLE cards (id TEXT NOT NULL, board_id INTEGER NOT NULL, column_id TEXT NOT NULL, "
            "title TEXT NOT NULL, details TEXT NOT NULL, position INTEGER NOT NULL, PRIMARY KEY (board_id, id))"
        )
        cursor.execute("INSERT INTO users (id, username, password_hash) VALUES (1, 'alice', 'hash')")
        cursor.execute("INSERT INTO boards (id, user_id, name) VALUES (42, 1, 'Alice Board')")
        cursor.execute(
            "INSERT INTO board_columns (id, board_id, title, position) VALUES ('backlog', 42, 'Backlog', 0)"
        )
        cursor.execute(
            "INSERT INTO cards (id, board_id, column_id, title, details, position) "
            "VALUES ('card-1', 42, 'backlog', 'Pre-migration card', '', 0)"
        )
        connection.commit()
    finally:
        connection.close()

    db.initialize_database()

    boards = db.list_boards_for_username("alice")
    assert boards is not None
    assert len(boards) == 1
    assert boards[0]["id"] == 42
    assert boards[0]["name"] == "Alice Board"
    assert boards[0]["createdAt"] is not None

    board = db.get_board("alice", 42)
    assert board["cards"]["card-1"]["title"] == "Pre-migration card"

    # A second board can now be created for the same user post-migration,
    # which the old UNIQUE(user_id) constraint would have rejected.
    second_board = db.create_board("alice", "Second Board")
    assert second_board is not None
    assert len(db.list_boards_for_username("alice")) == 2
