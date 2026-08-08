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


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def _create_default_board(cursor: sqlite3.Cursor, user_id: int, *, board_name: str, include_demo_cards: bool) -> None:
    cursor.execute("INSERT INTO boards (user_id, name) VALUES (?, ?)", (user_id, board_name))
    board_id = cursor.lastrowid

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
              user_id INTEGER NOT NULL UNIQUE,
              name TEXT NOT NULL,
              FOREIGN KEY (user_id) REFERENCES users (id)
            )
            """
        )
        # Column/card ids are chosen by the frontend (fixed slugs like "backlog",
        # or "card-<uuid>") and are only unique within a single board, so both
        # tables key on (board_id, id) rather than a bare id column. A bare id
        # PK would collide the instant a second user's board seeded the same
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
            _create_default_board(cursor, seed_user_id, board_name="Main Board", include_demo_cards=True)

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
        _create_default_board(cursor, user_id, board_name="Main Board", include_demo_cards=False)
        connection.commit()
        return user_id


def get_board_for_username(username: str) -> dict[str, Any] | None:
    with _connect() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT b.id AS board_id
            FROM users u
            JOIN boards b ON b.user_id = u.id
            WHERE u.username = ?
            """,
            (username,),
        )
        board_row = cursor.fetchone()
        if board_row is None:
            return None

        board_id = board_row["board_id"]

        cursor.execute(
            """
            SELECT id, title
            FROM board_columns
            WHERE board_id = ?
            ORDER BY position ASC
            """,
            (board_id,),
        )
        column_rows = cursor.fetchall()

        cursor.execute(
            """
            SELECT id, column_id, title, details
            FROM cards
            WHERE board_id = ?
            ORDER BY position ASC
            """,
            (board_id,),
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


def save_board_for_username(username: str, board: dict[str, Any]) -> bool:
    with _connect() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT b.id AS board_id
            FROM users u
            JOIN boards b ON b.user_id = u.id
            WHERE u.username = ?
            """,
            (username,),
        )
        board_row = cursor.fetchone()
        if board_row is None:
            return False

        board_id = board_row["board_id"]
        column_order: list[str] = board["columnOrder"]
        columns: dict[str, dict[str, Any]] = board["columns"]
        cards: dict[str, dict[str, str]] = board["cards"]

        cursor.execute("BEGIN")
        try:
            cursor.execute("DELETE FROM cards WHERE board_id = ?", (board_id,))
            cursor.execute("DELETE FROM board_columns WHERE board_id = ?", (board_id,))

            for position, column_id in enumerate(column_order):
                column = columns[column_id]
                cursor.execute(
                    """
                    INSERT INTO board_columns (id, board_id, title, position)
                    VALUES (?, ?, ?, ?)
                    """,
                    (column_id, board_id, column["title"], position),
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
                        (card_id, board_id, column_id, card["title"], card["details"], position),
                    )

            connection.commit()
            return True
        except sqlite3.Error:
            connection.rollback()
            raise
