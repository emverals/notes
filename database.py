import sqlite3
import os
from datetime import datetime, timezone

DB_PATH = "data/notes.db"


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db(db_path: str = DB_PATH) -> None:
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL DEFAULT '',
            body TEXT NOT NULL DEFAULT '',
            edited_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_notes_user_id ON notes(user_id)")
        conn.commit()
    finally:
        conn.close()


def create_user(conn: sqlite3.Connection, username: str, password_hash: str) -> int:
    cursor = conn.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        (username, password_hash),
    )
    conn.commit()
    return cursor.lastrowid


def get_user_by_username(conn: sqlite3.Connection, username: str) -> dict | None:
    row = conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    if row is None:
        return None
    return dict(row)


def create_note(conn: sqlite3.Connection, user_id: int, title: str, body: str) -> dict:
    edited_at = datetime.now(timezone.utc).isoformat()
    cursor = conn.execute(
        "INSERT INTO notes (user_id, title, body, edited_at) VALUES (?, ?, ?, ?)",
        (user_id, title, body, edited_at),
    )
    conn.commit()
    return {
        "id": cursor.lastrowid,
        "user_id": user_id,
        "title": title,
        "body": body,
        "edited_at": edited_at,
    }


def get_notes_by_user(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM notes WHERE user_id = ? ORDER BY edited_at DESC", (user_id,)
    ).fetchall()
    return [dict(r) for r in rows]


def get_note(conn: sqlite3.Connection, note_id: int, user_id: int) -> dict | None:
    row = conn.execute(
        "SELECT * FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id)
    ).fetchone()
    if row is None:
        return None
    return dict(row)


def update_note(
    conn: sqlite3.Connection, note_id: int, user_id: int, title: str, body: str
) -> dict | None:
    edited_at = datetime.now(timezone.utc).isoformat()
    cursor = conn.execute(
        "UPDATE notes SET title = ?, body = ?, edited_at = ? WHERE id = ? AND user_id = ?",
        (title, body, edited_at, note_id, user_id),
    )
    conn.commit()
    if cursor.rowcount == 0:
        return None
    return {
        "id": note_id,
        "user_id": user_id,
        "title": title,
        "body": body,
        "edited_at": edited_at,
    }


def delete_note(conn: sqlite3.Connection, note_id: int, user_id: int) -> bool:
    cursor = conn.execute(
        "DELETE FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id)
    )
    conn.commit()
    return cursor.rowcount > 0
