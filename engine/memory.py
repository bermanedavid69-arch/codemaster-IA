import sqlite3
import time
from pathlib import Path
from config import DB_PATH


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize() -> None:
    with connect() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, id)"
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS pending_actions (
                conversation_id TEXT PRIMARY KEY,
                action TEXT NOT NULL,
                expires_at REAL NOT NULL
            )"""
        )


def save_message(conversation_id: str, role: str, content: str) -> None:
    with connect() as connection:
        connection.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)",
            (conversation_id, role, content),
        )


def get_history(conversation_id: str, limit: int = 20) -> list[dict[str, str]]:
    with connect() as connection:
        rows = connection.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT ?",
            (conversation_id, limit),
        ).fetchall()
    return [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]


def set_pending_action(conversation_id: str, action: str, ttl_seconds: int = 300) -> None:
    with connect() as connection:
        connection.execute(
            """INSERT INTO pending_actions (conversation_id, action, expires_at)
               VALUES (?, ?, ?)
               ON CONFLICT(conversation_id) DO UPDATE SET
                   action=excluded.action, expires_at=excluded.expires_at""",
            (conversation_id, action, time.time() + ttl_seconds),
        )


def get_pending_action(conversation_id: str) -> str | None:
    with connect() as connection:
        row = connection.execute(
            "SELECT action, expires_at FROM pending_actions WHERE conversation_id = ?",
            (conversation_id,),
        ).fetchone()
        if row is None:
            return None
        if row["expires_at"] <= time.time():
            connection.execute(
                "DELETE FROM pending_actions WHERE conversation_id = ?", (conversation_id,)
            )
            return None
        return str(row["action"])


def clear_pending_action(conversation_id: str) -> None:
    with connect() as connection:
        connection.execute(
            "DELETE FROM pending_actions WHERE conversation_id = ?", (conversation_id,)
        )
