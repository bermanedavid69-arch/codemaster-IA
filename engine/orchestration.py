import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4

from config import DB_PATH


VALID_STEP_STATES = {"pending", "running", "completed", "failed", "blocked"}
VALID_PLAN_STATES = {"pending", "running", "paused", "completed", "failed", "blocked"}


@contextmanager
def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        with db:
            yield db
    finally:
        db.close()

def _now():
    return datetime.now(timezone.utc).isoformat()


def initialize_orchestration():
    with _connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS orchestration_plans (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            goal TEXT NOT NULL,
            status TEXT NOT NULL,
            current_step INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            recovery_note TEXT NOT NULL DEFAULT ''
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS orchestration_action_links (
            action_id TEXT PRIMARY KEY,
            plan_id TEXT NOT NULL,
            step_order INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES orchestration_plans(id) ON DELETE CASCADE
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS orchestration_steps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id TEXT NOT NULL,
            step_order INTEGER NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            result TEXT NOT NULL DEFAULT '',
            attempts INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES orchestration_plans(id) ON DELETE CASCADE,
            UNIQUE(plan_id, step_order)
        )""")


def _get_plan(db, plan_id):
    row = db.execute("SELECT * FROM orchestration_plans WHERE id=?", (plan_id,)).fetchone()
    if row is None:
        raise KeyError("Plan introuvable.")
    plan = dict(row)
    plan["steps"] = [
        dict(item) for item in db.execute(
            "SELECT step_order,description,status,result,attempts,updated_at "
            "FROM orchestration_steps WHERE plan_id=? ORDER BY step_order",
            (plan_id,)
        ).fetchall()
    ]
    return plan


def create_plan(title, goal, steps):
    title = str(title).strip()
    goal = str(goal).strip()
    if not title or len(title) > 160 or not goal or len(goal) > 3000:
        raise ValueError("Titre ou objectif invalide.")
    if not isinstance(steps, list) or not 1 <= len(steps) <= 50:
        raise ValueError("Un plan doit contenir de 1 à 50 étapes.")
    cleaned = [str(step).strip() for step in steps]
    if any(not step or len(step) > 600 for step in cleaned):
        raise ValueError("Chaque étape doit contenir de 1 à 600 caractères.")
    initialize_orchestration()
    plan_id = str(uuid4())
    now = _now()
    with _connect() as db:
        db.execute(
            "INSERT INTO orchestration_plans(id,title,goal,status,current_step,created_at,updated_at) "
            "VALUES(?,?,?,'pending',1,?,?)",
            (plan_id, title, goal, now, now)
        )
        db.executemany(
            "INSERT INTO orchestration_steps(plan_id,step_order,description,updated_at) VALUES(?,?,?,?)",
            [(plan_id, i, step, now) for i, step in enumerate(cleaned, 1)]
        )
        return _get_plan(db, plan_id)


def get_plan(plan_id):
    initialize_orchestration()
    with _connect() as db:
        return _get_plan(db, plan_id)


def list_plans(limit=50):
    initialize_orchestration()
    limit = max(1, min(int(limit), 100))
    with _connect() as db:
        ids = db.execute(
            "SELECT id FROM orchestration_plans ORDER BY updated_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [_get_plan(db, row["id"]) for row in ids]


def link_action_to_step(action_id, plan_id, step_order):
    if not action_id or len(str(action_id)) > 100:
        raise ValueError("Identifiant d'action invalide.")
    initialize_orchestration()
    with _connect() as db:
        plan = _get_plan(db, plan_id)
        step = next((item for item in plan["steps"] if item["step_order"] == step_order), None)
        if step is None or step["status"] != "running":
            raise ValueError("L'étape doit être en cours pour lier une action.")
        db.execute(
            "INSERT OR REPLACE INTO orchestration_action_links(action_id,plan_id,step_order,created_at) VALUES(?,?,?,?)",
            (str(action_id), plan_id, step_order, _now())
        )


def get_action_link(action_id):
    initialize_orchestration()
    with _connect() as db:
        row = db.execute(
            "SELECT plan_id,step_order FROM orchestration_action_links WHERE action_id=?",
            (str(action_id),)
        ).fetchone()
        return dict(row) if row else None


def complete_linked_action(action_id, status, result=""):
    link = get_action_link(action_id)
    if not link:
        return None
    final_status = "completed" if status == "success" else "blocked"
    return update_step(link["plan_id"], link["step_order"], final_status, result)


def _linked_action_state(db, action_id):
    tables = ("windows_action_plans", "action_plans", "self_improvement_proposals")
    for table in tables:
        exists = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
        ).fetchone()
        if not exists:
            continue
        row = db.execute(
            f"SELECT status FROM {table} WHERE id=?", (action_id,)
        ).fetchone()
        if row:
            return table, row["status"]
    return None, None


def recover_interrupted_plans():
    """Recover checkpoints without replaying an action that may already have run."""
    initialize_orchestration()
    now = _now()
    recovered = 0
    with _connect() as db:
        active = db.execute(
            "SELECT id FROM orchestration_plans WHERE status='running'"
        ).fetchall()
        for plan_row in active:
            plan_id = plan_row["id"]
            running_steps = db.execute(
                "SELECT step_order FROM orchestration_steps WHERE plan_id=? AND status='running'",
                (plan_id,)
            ).fetchall()
            has_blocked = False
            for step_row in running_steps:
                step_order = step_row["step_order"]
                link = db.execute(
                    "SELECT action_id FROM orchestration_action_links WHERE plan_id=? AND step_order=?",
                    (plan_id, step_order)
                ).fetchone()
                next_status = "pending"
                result = "Interruption détectée ; l'étape doit être vérifiée avant reprise."
                if link:
                    table, action_status = _linked_action_state(db, link["action_id"])
                    if action_status == "pending":
                        db.execute(
                            f"UPDATE {table} SET status='expired' WHERE id=? AND status='pending'",
                            (link["action_id"],)
                        )
                        result = "Proposition expirée au redémarrage ; l'action n'a pas été relancée."
                    elif action_status == "running":
                        next_status = "blocked"
                        has_blocked = True
                        result = "Interruption pendant l'exécution : vérifie manuellement l'effet sur Windows avant toute nouvelle tentative."
                    elif action_status in {"completed", "applied", "success"}:
                        next_status = "completed"
                        result = "Action précédente confirmée dans le journal ; étape récupérée."
                    elif action_status in {"failed", "rolled_back", "conflict", "rejected"}:
                        next_status = "blocked"
                        has_blocked = True
                        result = f"L'action liée s'est terminée avec le statut {action_status}."
                db.execute(
                    "UPDATE orchestration_steps SET status=?,result=?,updated_at=? WHERE plan_id=? AND step_order=?",
                    (next_status, result, now, plan_id, step_order)
                )
            steps = db.execute(
                "SELECT status FROM orchestration_steps WHERE plan_id=?", (plan_id,)
            ).fetchall()
            if all(item["status"] == "completed" for item in steps):
                plan_status = "completed"
            elif has_blocked or any(item["status"] in {"blocked", "failed"} for item in steps):
                plan_status = "blocked"
            else:
                plan_status = "paused"
            next_step = db.execute(
                "SELECT MIN(step_order) AS n FROM orchestration_steps WHERE plan_id=? AND status!='completed'",
                (plan_id,)
            ).fetchone()["n"]
            note = (
                "Reprise suspendue après redémarrage. Une étape interrompue pendant une action réelle est bloquée pour vérification."
                if plan_status != "completed" else "Toutes les étapes étaient terminées avant le redémarrage."
            )
            db.execute(
                "UPDATE orchestration_plans SET status=?,current_step=?,updated_at=?,recovery_note=? WHERE id=?",
                (plan_status, next_step or 1, now, note, plan_id)
            )
            recovered += 1
    return recovered


def resume_plan(plan_id):
    initialize_orchestration()
    now = _now()
    with _connect() as db:
        plan = _get_plan(db, plan_id)
        if plan["status"] in {"completed", "failed", "blocked"}:
            raise ValueError("Ce plan est terminé ou bloqué et ne peut pas être repris.")
        next_step = next((s for s in plan["steps"] if s["status"] != "completed"), None)
        if next_step is None:
            db.execute(
                "UPDATE orchestration_plans SET status='completed',updated_at=? WHERE id=?",
                (now, plan_id)
            )
            return _get_plan(db, plan_id)
        db.execute(
            "UPDATE orchestration_plans SET status='running',current_step=?,updated_at=?,recovery_note='' WHERE id=?",
            (next_step["step_order"], now, plan_id)
        )
        return _get_plan(db, plan_id)


def claim_next_step(plan_id):
    """Return one step only. This is a checkpoint, not permission to execute it."""
    initialize_orchestration()
    now = _now()
    with _connect() as db:
        plan = _get_plan(db, plan_id)
        if plan["status"] != "running":
            raise ValueError("Le plan doit être repris explicitement avant de demander une étape.")
        step = next((s for s in plan["steps"] if s["status"] != "completed"), None)
        if step is None:
            db.execute(
                "UPDATE orchestration_plans SET status='completed',updated_at=? WHERE id=?",
                (now, plan_id)
            )
            return {"status": "completed", "plan": _get_plan(db, plan_id)}
        if step["status"] in {"failed", "blocked"}:
            raise ValueError("L'étape est en échec ou bloquée. Corrige-la avant de poursuivre.")
        if step["status"] == "running":
            raise ValueError("Cette étape est déjà en cours ou attend une approbation. Vérifie son action avant de la relancer.")
        db.execute(
            "UPDATE orchestration_steps SET status='running',attempts=attempts+1,updated_at=? "
            "WHERE plan_id=? AND step_order=?",
            (now, plan_id, step["step_order"])
        )
        return {
            "status": "awaiting_supervised_action",
            "plan_id": plan_id,
            "step_order": step["step_order"],
            "description": step["description"],
            "execution_authorized": False,
            "message": "Cette étape doit être préparée puis approuvée séparément."
        }


def update_step(plan_id, step_order, status, result=""):
    if status not in VALID_STEP_STATES - {"pending"}:
        raise ValueError("Statut d'étape invalide.")
    initialize_orchestration()
    now = _now()
    with _connect() as db:
        plan = _get_plan(db, plan_id)
        current = next((s for s in plan["steps"] if s["step_order"] == step_order), None)
        if current is None:
            raise KeyError("Étape introuvable.")
        if current["status"] == "completed":
            raise ValueError("Une étape terminée ne peut pas être réécrite.")
        db.execute(
            "UPDATE orchestration_steps SET status=?,result=?,updated_at=? WHERE plan_id=? AND step_order=?",
            (status, str(result)[:4000], now, plan_id, step_order)
        )
        steps = db.execute(
            "SELECT step_order,status FROM orchestration_steps WHERE plan_id=? ORDER BY step_order",
            (plan_id,)
        ).fetchall()
        all_done = all(item["status"] == "completed" for item in steps)
        blocked = status in {"failed", "blocked"}
        plan_status = "completed" if all_done else ("blocked" if blocked else "paused")
        next_step = next((item["step_order"] for item in steps if item["status"] != "completed"), step_order)
        db.execute(
            "UPDATE orchestration_plans SET status=?,current_step=?,updated_at=? WHERE id=?",
            (plan_status, next_step, now, plan_id)
        )
        return _get_plan(db, plan_id)
