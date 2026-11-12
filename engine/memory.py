import sqlite3
from contextlib import contextmanager
from uuid import uuid4
from config import DB_PATH


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

@contextmanager
def _connection():
    connection = connect()
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize() -> None:
    with _connection() as connection:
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
            """CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                root_path TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT,
                category TEXT NOT NULL,
                memory_key TEXT NOT NULL,
                value TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'user',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
            )"""
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_memories_project ON memories(project_id, category)"
        )


def save_message(conversation_id: str, role: str, content: str) -> None:
    with _connection() as connection:
        connection.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)",
            (conversation_id, role, content),
        )


def get_history(conversation_id: str, limit: int = 20) -> list[dict[str, str]]:
    with _connection() as connection:
        rows = connection.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT ?",
            (conversation_id, limit),
        ).fetchall()
    return [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]


def create_project(name: str, description: str, root_path: str) -> dict:
    project_id = str(uuid4())
    with _connection() as connection:
        connection.execute(
            "INSERT INTO projects (id, name, description, root_path) VALUES (?, ?, ?, ?)",
            (project_id, name, description, root_path),
        )
        row = connection.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    return dict(row)


def list_projects() -> list[dict]:
    with _connection() as connection:
        rows = connection.execute("SELECT * FROM projects ORDER BY updated_at DESC").fetchall()
    return [dict(row) for row in rows]


def add_memory(project_id: str | None, category: str, key: str, value: str, source: str = "user") -> dict:
    with _connection() as connection:
        cursor = connection.execute(
            """INSERT INTO memories (project_id, category, memory_key, value, source)
               VALUES (?, ?, ?, ?, ?)""",
            (project_id, category, key, value, source),
        )
        row = connection.execute("SELECT * FROM memories WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return dict(row)


def list_memories(project_id: str | None = None, limit: int = 100) -> list[dict]:
    limit = max(1, min(int(limit), 300))
    with _connection() as connection:
        if project_id:
            rows = connection.execute(
                "SELECT * FROM memories WHERE project_id = ? ORDER BY updated_at DESC LIMIT ?",
                (project_id, limit),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM memories WHERE project_id IS NULL ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
    return [dict(row) for row in rows]


def delete_memory(memory_id: int) -> bool:
    with _connection() as connection:
        cursor = connection.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
    return cursor.rowcount > 0



def relevant_memories(query: str, project_id: str | None = None, limit: int = 8) -> list[dict]:
    import re

    terms = {
        term.casefold()
        for term in re.findall(r"[\wÀ-ÿ-]{3,}", query)
        if term.casefold() not in {"avec", "dans", "pour", "plus", "mais", "comment", "faire", "cette", "cela", "est-ce"}
    }
    if not terms:
        return []
    limit = max(1, min(int(limit), 12))
    with _connection() as connection:
        if project_id:
            rows = connection.execute(
                """SELECT * FROM memories
                   WHERE project_id = ? OR project_id IS NULL
                   ORDER BY updated_at DESC LIMIT 200""",
                (project_id,)
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM memories WHERE project_id IS NULL ORDER BY updated_at DESC LIMIT 200"
            ).fetchall()
    ranked = []
    for row in rows:
        item = dict(row)
        haystack = " ".join((item["category"], item["memory_key"], item["value"])).casefold()
        score = sum(1 for term in terms if term in haystack)
        if score:
            ranked.append((score, item))
    ranked.sort(key=lambda pair: (pair[0], pair[1]["updated_at"]), reverse=True)
    return [item for _, item in ranked[:limit]]



def update_memory(memory_id: int, category: str, key: str, value: str) -> bool:
    with _connection() as connection:
        cursor = connection.execute(
            """UPDATE memories SET category=?, memory_key=?, value=?,
               updated_at=CURRENT_TIMESTAMP WHERE id=?""",
            (category, key, value, memory_id)
        )
    return cursor.rowcount > 0


def search_memories(query: str, project_id: str | None = None, limit: int = 50) -> list[dict]:
    import re
    terms = list(dict.fromkeys(
        term.casefold() for term in re.findall(r"[\wÀ-ÿ-]{2,}", query)
    ))
    if not terms:
        return []
    limit = max(1, min(int(limit), 100))
    with _connection() as connection:
        if project_id:
            rows = connection.execute(
                "SELECT * FROM memories WHERE project_id=? OR project_id IS NULL ORDER BY updated_at DESC LIMIT 500",
                (project_id,)
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM memories WHERE project_id IS NULL ORDER BY updated_at DESC LIMIT 500"
            ).fetchall()
    ranked = []
    for row in rows:
        item = dict(row)
        haystack = " ".join((item["category"], item["memory_key"], item["value"])).casefold()
        score = sum(1 for term in terms if term in haystack)
        if score:
            ranked.append((score, item))
    ranked.sort(key=lambda pair: (pair[0], pair[1]["updated_at"]), reverse=True)
    return [item for _, item in ranked[:limit]]
