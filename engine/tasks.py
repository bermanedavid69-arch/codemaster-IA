import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4

from config import DB_PATH


@contextmanager
def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()

def initialize_tasks():
    with _connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS agent_tasks (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, goal TEXT NOT NULL,
            status TEXT NOT NULL, current_step INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS agent_task_steps (
            id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL,
            step_order INTEGER NOT NULL, description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending', result TEXT NOT NULL DEFAULT '',
            FOREIGN KEY(task_id) REFERENCES agent_tasks(id) ON DELETE CASCADE,
            UNIQUE(task_id, step_order)
        )""")


def create_task(title: str, goal: str, steps: list[str]) -> dict:
    if not isinstance(title, str) or not isinstance(goal, str) or not isinstance(steps, list):
        raise ValueError("Le titre, l'objectif et les étapes doivent être des textes et une liste.")
    title, goal = title.strip(), goal.strip()
    if any(not isinstance(step, str) for step in steps):
        raise ValueError("Chaque étape doit être un texte.")
    cleaned = [step.strip() for step in steps if step.strip()]
    if not title or not goal or not cleaned or len(cleaned) > 30:
        raise ValueError("Une tâche exige un titre, un objectif et de 1 à 30 étapes.")
    if len(title) > 160 or len(goal) > 3000 or any(len(step) > 500 for step in cleaned):
        raise ValueError("Une donnée de tâche dépasse la taille autorisée.")
    initialize_tasks()
    task_id = str(uuid4())
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as db:
        db.execute(
            "INSERT INTO agent_tasks(id,title,goal,status,current_step,created_at,updated_at) VALUES(?,?,?,'pending',0,?,?)",
            (task_id, title, goal, now, now)
        )
        db.executemany(
            "INSERT INTO agent_task_steps(task_id,step_order,description) VALUES(?,?,?)",
            [(task_id, index, step) for index, step in enumerate(cleaned, 1)]
        )
    return get_task(task_id)


def get_task(task_id: str) -> dict:
    initialize_tasks()
    with _connect() as db:
        row = db.execute("SELECT * FROM agent_tasks WHERE id=?", (task_id,)).fetchone()
        if row is None:
            raise KeyError("Tâche introuvable.")
        steps = db.execute(
            "SELECT step_order,description,status,result FROM agent_task_steps WHERE task_id=? ORDER BY step_order",
            (task_id,)
        ).fetchall()
    item = dict(row)
    item["steps"] = [dict(step) for step in steps]
    return item


def list_tasks(limit: int = 50) -> list[dict]:
    initialize_tasks()
    limit = max(1, min(int(limit), 100))
    with _connect() as db:
        rows = db.execute("SELECT id FROM agent_tasks ORDER BY updated_at DESC LIMIT ?", (limit,)).fetchall()
    return [get_task(row["id"]) for row in rows]


def update_step(task_id: str, step_order: int, status: str, result: str = "") -> dict:
    if status not in {"in_progress", "completed", "blocked", "pending"}:
        raise ValueError("Statut d'étape invalide.")
    initialize_tasks()
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as db:
        row = db.execute(
            "SELECT id FROM agent_task_steps WHERE task_id=? AND step_order=?",
            (task_id, step_order)
        ).fetchone()
        if row is None:
            raise KeyError("Étape introuvable.")
        db.execute(
            "UPDATE agent_task_steps SET status=?,result=? WHERE task_id=? AND step_order=?",
            (status, result[:4000], task_id, step_order)
        )
        remaining = db.execute(
            "SELECT COUNT(*) AS n FROM agent_task_steps WHERE task_id=? AND status!='completed'",
            (task_id,)
        ).fetchone()["n"]
        current = db.execute(
            "SELECT MIN(step_order) AS n FROM agent_task_steps WHERE task_id=? AND status!='completed'",
            (task_id,)
        ).fetchone()["n"]
        task_status = "completed" if remaining == 0 else ("blocked" if status == "blocked" else "in_progress")
        db.execute(
            "UPDATE agent_tasks SET status=?,current_step=?,updated_at=? WHERE id=?",
            (task_status, current or step_order, now, task_id)
        )
    return get_task(task_id)
