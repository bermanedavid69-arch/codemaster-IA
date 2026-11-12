import json
from datetime import datetime, timezone
from memory import connect


def ensure_table() -> None:
    with connect() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                details TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )"""
        )


def log_event(event_type: str, details: dict, status: str = "recorded") -> None:
    ensure_table()
    safe_details = json.dumps(details, ensure_ascii=False, default=str)
    with connect() as connection:
        connection.execute(
            "INSERT INTO audit_events (event_type, details, status, created_at) VALUES (?, ?, ?, ?)",
            (event_type, safe_details, status, datetime.now(timezone.utc).isoformat())
        )


def recent_events(limit: int = 50) -> list[dict]:
    ensure_table()
    limit = max(1, min(int(limit), 200))
    with connect() as connection:
        rows = connection.execute(
            "SELECT event_type, details, status, created_at FROM audit_events ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()
    return [dict(row) for row in rows]
