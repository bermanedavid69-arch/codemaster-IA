import difflib
import hashlib
import json
import os
import secrets
import sqlite3
from contextlib import contextmanager
import tempfile
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from config import DATA_DIR, DB_PATH
from security import WorkspaceAccessError, resolve_workspace_path
from workspace import MAX_READ_BYTES, TEXT_SUFFIXES

MAX_WRITE_BYTES = 200_000
PLAN_TTL_MINUTES = 10
_lock = threading.RLock()


class ActionError(ValueError):
    pass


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

def initialize_actions():
    with _connect() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS action_plans (
                id TEXT PRIMARY KEY,
                token_hash TEXT NOT NULL UNIQUE,
                path TEXT NOT NULL,
                content TEXT NOT NULL,
                base_hash TEXT,
                applied_hash TEXT,
                backup_path TEXT,
                status TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                applied_at TEXT
            )"""
        )


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _target(path: str) -> Path:
    if not path or not path.strip():
        raise ActionError("Le chemin du fichier est obligatoire.")
    target = resolve_workspace_path(path)
    if target.suffix.lower() not in TEXT_SUFFIXES:
        raise ActionError("Cette extension de fichier n'est pas autorisée en écriture.")
    if not target.parent.exists() or not target.parent.is_dir():
        raise ActionError("Le dossier parent doit déjà exister dans le workspace.")
    if target.exists() and not target.is_file():
        raise ActionError("La cible doit être un fichier ordinaire.")
    return target


def preview_write(path: str, content: str) -> dict:
    initialize_actions()
    if len(content.encode("utf-8")) > MAX_WRITE_BYTES:
        raise ActionError(f"Contenu trop volumineux. Limite : {MAX_WRITE_BYTES} octets.")
    target = _target(path)
    if target.exists() and target.stat().st_size > MAX_READ_BYTES:
        raise ActionError("Le fichier existant dépasse la taille maximale autorisée.")
    old_bytes = target.read_bytes() if target.exists() else b""
    if len(old_bytes) > MAX_READ_BYTES:
        raise ActionError("Le fichier existant dépasse la taille maximale autorisée.")
    try:
        old_text = old_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ActionError("Le fichier existant n'est pas un fichier texte UTF-8 valide.") from exc
    if target.exists() and old_text == content:
        raise ActionError("Aucune modification : le contenu proposé est identique.")
    diff = "".join(difflib.unified_diff(
        old_text.splitlines(keepends=True),
        content.splitlines(keepends=True),
        fromfile=f"avant/{path}" if target.exists() else "/dev/null",
        tofile=f"apres/{path}",
    ))
    action_id = str(uuid4())
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=PLAN_TTL_MINUTES)
    with _connect() as connection:
        connection.execute(
            """INSERT INTO action_plans
               (id, token_hash, path, content, base_hash, status, expires_at, created_at)
               VALUES (?, ?, ?, ?, ?, 'pending', ?, ?)""",
            (action_id, _digest(token.encode()), path, content,
             _digest(old_bytes) if target.exists() else None,
             expires.isoformat(), now.isoformat())
        )
    return {
        "action_id": action_id,
        "path": path,
        "operation": "create" if not target.exists() else "update",
        "risk": "reversible",
        "requires_confirmation": True,
        "diff": diff[:30000],
        "diff_truncated": len(diff) > 30000,
        "confirmation_token": token,
        "expires_at": expires.isoformat(),
        "message": "Aucun fichier n'a encore été modifié. Le jeton autorise une seule exécution pendant 10 minutes."
    }


def apply_write(token: str) -> dict:
    initialize_actions()
    if not token or len(token) > 200:
        raise ActionError("Jeton de confirmation invalide.")
    with _lock:
        with _connect() as connection:
            row = connection.execute(
                "SELECT * FROM action_plans WHERE token_hash = ?",
                (_digest(token.encode()),)
            ).fetchone()
        if row is None:
            raise ActionError("Confirmation inconnue ou déjà utilisée.")
        if row["status"] != "pending":
            raise ActionError("Cette confirmation a déjà été utilisée ou annulée.")
        if datetime.fromisoformat(row["expires_at"]) < datetime.now(timezone.utc):
            with _connect() as connection:
                connection.execute("UPDATE action_plans SET status='expired' WHERE id=?", (row["id"],))
            raise ActionError("La confirmation a expiré. Prépare une nouvelle prévisualisation.")

        target = _target(row["path"])
        if target.exists() and target.stat().st_size > MAX_READ_BYTES:
            raise ActionError("Le fichier a dépassé la taille maximale autorisée depuis la prévisualisation.")
        current = target.read_bytes() if target.exists() else None
        current_hash = _digest(current) if current is not None else None
        if current_hash != row["base_hash"]:
            with _connect() as connection:
                connection.execute("UPDATE action_plans SET status='conflict' WHERE id=?", (row["id"],))
            raise ActionError("Le fichier a changé depuis la prévisualisation. Prépare un nouveau diff.")

        backup_path = None
        if current is not None:
            backup_dir = DATA_DIR / "backups"
            backup_dir.mkdir(parents=True, exist_ok=True)
            backup_path = backup_dir / f"{row['id']}.bak"
            backup_path.write_bytes(current)

        new_bytes = row["content"].encode("utf-8")
        temp_name = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb", dir=str(target.parent), prefix=".codemaster-", suffix=".tmp", delete=False
            ) as temp_file:
                temp_name = temp_file.name
                temp_file.write(new_bytes)
                temp_file.flush()
                os.fsync(temp_file.fileno())
            os.replace(temp_name, target)
        except OSError:
            if temp_name:
                Path(temp_name).unlink(missing_ok=True)
            raise

        applied_hash = _digest(new_bytes)
        with _connect() as connection:
            connection.execute(
                """UPDATE action_plans SET status='applied', applied_hash=?,
                   backup_path=?, applied_at=? WHERE id=? AND status='pending'""",
                (applied_hash, str(backup_path) if backup_path else None,
                 datetime.now(timezone.utc).isoformat(), row["id"])
            )
        return {
            "action_id": row["id"],
            "path": row["path"],
            "status": "applied",
            "backup_created": backup_path is not None,
            "rollback_available": True,
            "message": "Modification appliquée. Le contenu a été écrit et peut être vérifié."
        }


def rollback_write(action_id: str) -> dict:
    initialize_actions()
    with _lock:
        with _connect() as connection:
            row = connection.execute(
                "SELECT * FROM action_plans WHERE id = ?", (action_id,)
            ).fetchone()
        if row is None or row["status"] != "applied":
            raise ActionError("Cette action n'est pas disponible pour restauration.")
        target = _target(row["path"])
        if not target.exists() or not target.is_file():
            raise ActionError("Le fichier a disparu ; restauration automatique refusée.")
        if _digest(target.read_bytes()) != row["applied_hash"]:
            raise ActionError("Le fichier a été modifié après l'action. Restauration refusée pour éviter d'écraser ces changements.")
        if row["backup_path"]:
            backup = Path(row["backup_path"])
            if not backup.is_file():
                raise ActionError("La sauvegarde est introuvable.")
            restored = backup.read_bytes()
            target.write_bytes(restored)
        else:
            target.unlink()
        with _connect() as connection:
            connection.execute("UPDATE action_plans SET status='rolled_back' WHERE id=?", (action_id,))
        return {"action_id": action_id, "path": row["path"], "status": "rolled_back"}


def list_pending_writes(limit: int = 30) -> list[dict]:
    initialize_actions()
    limit = max(1, min(int(limit), 100))
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as connection:
        rows = connection.execute(
            "SELECT * FROM action_plans WHERE status='pending' AND expires_at>=? ORDER BY created_at DESC LIMIT ?",
            (now, limit)
        ).fetchall()
    results = []
    for row in rows:
        try:
            target = _target(row["path"])
            current = target.read_bytes() if target.exists() else b""
            old_text = current.decode("utf-8", errors="replace")
            diff = "".join(difflib.unified_diff(
                old_text.splitlines(keepends=True),
                row["content"].splitlines(keepends=True),
                fromfile=f"a/{row['path']}",
                tofile=f"b/{row['path']}"
            ))
            results.append({
                "action_id": row["id"],
                "path": row["path"],
                "operation": "update" if target.exists() else "create",
                "diff": diff[:30000],
                "expires_at": row["expires_at"]
            })
        except (ActionError, OSError):
            continue
    return results
