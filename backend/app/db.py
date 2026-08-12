import sqlite3
from pathlib import Path
from typing import Any

from .security import hash_password

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "app.db"

DEFAULT_COLUMNS = [
    ("backlog", "Backlog", 0),
    ("ready", "Ready", 1),
    ("inProgress", "In Progress", 2),
    ("review", "Review", 3),
    ("done", "Done", 4),
]

DEFAULT_CARDS = [
    ("card-1", "backlog", "Design board shell", "Create a clean layout with responsive columns and spacing.", 0),
    ("card-2", "backlog", "Define Kanban palette", "Apply accent yellow, blue, purple, navy, and gray text tokens.", 1),
    ("card-3", "ready", "Plan drag interactions", "Keep movement intuitive with clear drag handle affordances.", 0),
    ("card-4", "inProgress", "Build card form", "Support title and details only, with simple validation.", 0),
    ("card-5", "done", "MVP scope freeze", "Exclude archive, filters, persistence, and user management.", 0),
]

SEED_USERNAME = "user"
SEED_PASSWORD = "password"
DEFAULT_BOARD_NAME = "Main Board"


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def _create_board_row(cursor: sqlite3.Cursor, user_id: int, name: str) -> int:
    cursor.execute(
        """
        INSERT INTO boards (user_id, name, created_at, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """,
        (user_id, name),
    )
    return cursor.lastrowid


def _create_default_board(cursor: sqlite3.Cursor, user_id: int, *, board_name: str, include_demo_cards: bool) -> int:
    board_id = _create_board_row(cursor, user_id, board_name)

    for column_id, title, position in DEFAULT_COLUMNS:
        cursor.execute(
            """
            INSERT INTO board_columns (id, board_id, title, position)
            VALUES (?, ?, ?, ?)
            """,
            (column_id, board_id, title, position),
        )

    if include_demo_cards:
        for card_id, column_id, title, details, position in DEFAULT_CARDS:
            cursor.execute(
                """
                INSERT INTO cards (id, board_id, column_id, title, details, position)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (card_id, board_id, column_id, title, details, position),
            )

    return board_id


def _migrate_boards_table_if_needed(cursor: sqlite3.Cursor) -> None:
    """Upgrade a pre-Part-12 `boards` table (one row per user, UNIQUE(user_id),
    no timestamps) to the multi-board schema in place, preserving board ids so
    `board_columns`/`cards` foreign keys keep pointing at the right rows."""
    cursor.execute("PRAGMA table_info(boards)")
    columns = {row["name"] for row in cursor.fetchall()}
    if not columns or "created_at" in columns:
        return

    cursor.execute("ALTER TABLE boards RENAME TO boards_pre_v12")
    cursor.execute(
        """
        CREATE TABLE boards (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL,
          name TEXT NOT NULL,
          created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
          updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
          FOREIGN KEY (user_id) REFERENCES users (id)
        )
        """
    )
    cursor.execute(
        """
        INSERT INTO boards (id, user_id, name, created_at, updated_at)
        SELECT id, user_id, name, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP FROM boards_pre_v12
        """
    )
    cursor.execute("DROP TABLE boards_pre_v12")


def initialize_database() -> None:
    with _connect() as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              username TEXT NOT NULL UNIQUE,
              password_hash TEXT NOT NULL,
              created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS boards (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id INTEGER NOT NULL,
              name TEXT NOT NULL,
              created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
              updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
              FOREIGN KEY (user_id) REFERENCES users (id)
            )
            """
        )
        _migrate_boards_table_if_needed(cursor)
        # Column/card ids are chosen by the frontend (fixed slugs like "backlog",
        # or "card-<uuid>") and are only unique within a single board, so both
        # tables key on (board_id, id) rather than a bare id column. A bare id
        # PK would collide the instant a second board seeded the same
        # "backlog"/"ready"/... column ids.
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS board_columns (
              id TEXT NOT NULL,
              board_id INTEGER NOT NULL,
              title TEXT NOT NULL,
              position INTEGER NOT NULL,
              PRIMARY KEY (board_id, id),
              FOREIGN KEY (board_id) REFERENCES boards (id)
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS cards (
              id TEXT NOT NULL,
              board_id INTEGER NOT NULL,
              column_id TEXT NOT NULL,
              title TEXT NOT NULL,
              details TEXT NOT NULL,
              position INTEGER NOT NULL,
              PRIMARY KEY (board_id, id),
              FOREIGN KEY (board_id) REFERENCES boards (id)
            )
            """
        )

        cursor.execute("SELECT id FROM users WHERE username = ?", (SEED_USERNAME,))
        if cursor.fetchone() is None:
            cursor.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (SEED_USERNAME, hash_password(SEED_PASSWORD)),
            )
            seed_user_id = cursor.lastrowid
            _create_default_board(cursor, seed_user_id, board_name=DEFAULT_BOARD_NAME, include_demo_cards=True)

        connection.commit()


def get_user_by_username(username: str) -> dict[str, Any] | None:
    with _connect() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,),
        )
        row = cursor.fetchone()
    if row is None:
        return None
    return {"id": row["id"], "username": row["username"], "password_hash": row["password_hash"]}


def get_username_by_id(user_id: int) -> str | None:
    with _connect() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT username FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
    return row["username"] if row is not None else None


def create_user(username: str, password_hash: str) -> int | None:
    """Create a user with a default board. Returns the new user id, or None
    if the username is already taken."""
    with _connect() as connection:
        cursor = connection.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash),
            )
        except sqlite3.IntegrityError:
            return None

        user_id = cursor.lastrowid
        _create_default_board(cursor, user_id, board_name=DEFAULT_BOARD_NAME, include_demo_cards=False)
        connection.commit()
        return user_id


def _row_to_board_summary(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }


def _find_owned_board_id(cursor: sqlite3.Cursor, username: str, board_id: int) -> int | None:
    cursor.execute(
        """
        SELECT b.id AS board_id
        FROM users u
        JOIN boards b ON b.user_id = u.id
        WHERE u.username = ? AND b.id = ?
        """,
        (username, board_id),
    )
    row = cursor.fetchone()
    return row["board_id"] if row is not None else None


def list_boards_for_username(username: str) -> list[dict[str, Any]] | None:
    """Returns board metadata for every board owned by the user, oldest
    first, or None if the user does not exist."""
    with _connect() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cursor.fetchone() is None:
            return None

        cursor.execute(
            """
            SELECT b.id, b.name, b.created_at, b.updated_at
            FROM boards b
            JOIN users u ON u.id = b.user_id
            WHERE u.username = ?
            ORDER BY b.created_at ASC, b.id ASC
            """,
            (username,),
        )
        rows = cursor.fetchall()
    return [_row_to_board_summary(row) for row in rows]


def create_board(username: str, name: str) -> dict[str, Any] | None:
    """Creates a new, empty board (default columns, no cards) for the user.
    Returns board metadata, or None if the user does not exist."""
    with _connect() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        user_row = cursor.fetchone()
        if user_row is None:
            return None

        board_id = _create_default_board(cursor, user_row["id"], board_name=name, include_demo_cards=False)
        cursor.execute("SELECT id, name, created_at, updated_at FROM boards WHERE id = ?", (board_id,))
        board_row = cursor.fetchone()
        connection.commit()
    return _row_to_board_summary(board_row)


def rename_board(username: str, board_id: int, name: str) -> dict[str, Any] | None:
    """Ownership-checked rename. Returns updated board metadata, or None if
    the board doesn't exist or isn't owned by this user."""
    with _connect() as connection:
        cursor = connection.cursor()
        owned_board_id = _find_owned_board_id(cursor, username, board_id)
        if owned_board_id is None:
            return None

        cursor.execute(
            "UPDATE boards SET name = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (name, owned_board_id),
        )
        cursor.execute("SELECT id, name, created_at, updated_at FROM boards WHERE id = ?", (owned_board_id,))
        board_row = cursor.fetchone()
        connection.commit()
    return _row_to_board_summary(board_row)


def delete_board(username: str, board_id: int) -> bool:
    """Ownership-checked delete, cascading to the board's columns and cards.
    Returns True if a board was deleted."""
    with _connect() as connection:
        cursor = connection.cursor()
        owned_board_id = _find_owned_board_id(cursor, username, board_id)
        if owned_board_id is None:
            return False

        cursor.execute("BEGIN")
        cursor.execute("DELETE FROM cards WHERE board_id = ?", (owned_board_id,))
        cursor.execute("DELETE FROM board_columns WHERE board_id = ?", (owned_board_id,))
        cursor.execute("DELETE FROM boards WHERE id = ?", (owned_board_id,))
        connection.commit()
    return True


def get_board(username: str, board_id: int) -> dict[str, Any] | None:
    """Ownership-checked fetch of a board's column/card content."""
    with _connect() as connection:
        cursor = connection.cursor()
        owned_board_id = _find_owned_board_id(cursor, username, board_id)
        if owned_board_id is None:
            return None

        cursor.execute(
            """
            SELECT id, title
            FROM board_columns
            WHERE board_id = ?
            ORDER BY position ASC
            """,
            (owned_board_id,),
        )
        column_rows = cursor.fetchall()

        cursor.execute(
            """
            SELECT id, column_id, title, details
            FROM cards
            WHERE board_id = ?
            ORDER BY position ASC
            """,
            (owned_board_id,),
        )
        card_rows = cursor.fetchall()

    cards: dict[str, dict[str, str]] = {}
    for row in card_rows:
        cards[row["id"]] = {
            "id": row["id"],
            "title": row["title"],
            "details": row["details"],
        }

    column_cards: dict[str, list[str]] = {}
    for row in card_rows:
        column_cards.setdefault(row["column_id"], []).append(row["id"])

    columns: dict[str, dict[str, Any]] = {}
    column_order: list[str] = []
    for row in column_rows:
        column_id = row["id"]
        column_order.append(column_id)
        columns[column_id] = {
            "id": column_id,
            "title": row["title"],
            "cardIds": column_cards.get(column_id, []),
        }

    return {
        "columnOrder": column_order,
        "columns": columns,
        "cards": cards,
    }


def save_board(username: str, board_id: int, board: dict[str, Any]) -> bool:
    """Ownership-checked overwrite of a board's column/card content."""
    with _connect() as connection:
        cursor = connection.cursor()
        owned_board_id = _find_owned_board_id(cursor, username, board_id)
        if owned_board_id is None:
            return False

        column_order: list[str] = board["columnOrder"]
        columns: dict[str, dict[str, Any]] = board["columns"]
        cards: dict[str, dict[str, str]] = board["cards"]

        cursor.execute("BEGIN")
        try:
            cursor.execute("DELETE FROM cards WHERE board_id = ?", (owned_board_id,))
            cursor.execute("DELETE FROM board_columns WHERE board_id = ?", (owned_board_id,))

            for position, column_id in enumerate(column_order):
                column = columns[column_id]
                cursor.execute(
                    """
                    INSERT INTO board_columns (id, board_id, title, position)
                    VALUES (?, ?, ?, ?)
                    """,
                    (column_id, owned_board_id, column["title"], position),
                )

            for column_id in column_order:
                card_ids = columns[column_id]["cardIds"]
                for position, card_id in enumerate(card_ids):
                    card = cards[card_id]
                    cursor.execute(
                        """
                        INSERT INTO cards (id, board_id, column_id, title, details, position)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (card_id, owned_board_id, column_id, card["title"], card["details"], position),
                    )

            cursor.execute(
                "UPDATE boards SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (owned_board_id,),
            )
            connection.commit()
            return True
        except sqlite3.Error:
            connection.rollback()
            raise
