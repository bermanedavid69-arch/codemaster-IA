import hashlib
import re
import secrets
import sqlite3
from contextlib import contextmanager
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from config import DB_PATH, ROOT_DIR, WORKSPACE_DIR

TOKEN_TTL_MINUTES = 5
PACKAGE_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")


@contextmanager
def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()

def initialize_commands():
    with _connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS command_plans (
            id TEXT PRIMARY KEY, token_hash TEXT NOT NULL UNIQUE,
            command_name TEXT NOT NULL, package_name TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL, expires_at TEXT NOT NULL, created_at TEXT NOT NULL
        )""")


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def preview_command(command_name: str, package_name: str = "") -> dict:
    initialize_commands()
    if command_name not in {"python_version", "ollama_models", "git_status", "python_tests", "install_python_package"}:
        raise ValueError("Commande non autorisée.")
    if command_name == "install_python_package":
        package_name = package_name.strip()
        if not PACKAGE_PATTERN.fullmatch(package_name):
            raise ValueError("Nom de paquet Python invalide.")
    elif package_name:
        raise ValueError("Cette commande n'accepte pas de paquet.")
    import uuid
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=TOKEN_TTL_MINUTES)
    plan_id = str(uuid.uuid4())
    with _connect() as db:
        db.execute(
            "INSERT INTO command_plans(id,token_hash,command_name,package_name,status,expires_at,created_at) VALUES(?,?,?,?,'pending',?,?)",
            (plan_id, _hash(token), command_name, package_name, expires.isoformat(), now.isoformat())
        )
    descriptions = {
        "python_version": "Afficher la version de Python.",
        "ollama_models": "Lister les modèles Ollama installés.",
        "git_status": "Afficher les changements Git du workspace.",
        "python_tests": "Exécuter les tests unittest présents dans le workspace.",
        "install_python_package": f"Installer le paquet Python « {package_name} » avec pip. Le paquet peut exécuter du code pendant l'installation."
    }
    return {
        "plan_id": plan_id, "confirmation_token": token,
        "command": command_name, "description": descriptions[command_name],
        "expires_at": expires.isoformat(), "requires_confirmation": True
    }


def execute_approved(token: str) -> dict:
    initialize_commands()
    now = datetime.now(timezone.utc)
    with _connect() as db:
        row = db.execute(
            "SELECT * FROM command_plans WHERE token_hash=? AND status='pending'",
            (_hash(token),)
        ).fetchone()
        if row is None:
            raise ValueError("Confirmation inconnue, déjà utilisée ou expirée.")
        if datetime.fromisoformat(row["expires_at"]) < now:
            db.execute("UPDATE command_plans SET status='expired' WHERE id=?", (row["id"],))
            raise ValueError("La confirmation a expiré. Prépare une nouvelle demande.")
        db.execute("UPDATE command_plans SET status='running' WHERE id=?", (row["id"],))
    name, package = row["command_name"], row["package_name"]
    commands = {
        "python_version": [sys.executable, "--version"],
        "ollama_models": ["ollama", "list"],
        "git_status": ["git", "status", "--short"],
        "python_tests": [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        "install_python_package": [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", package]
    }
    args = commands[name]
    working_directory = WORKSPACE_DIR
    try:
        if name in {"ollama_models", "git_status"}:
            import shutil
            executable = shutil.which(args[0])
            if not executable:
                return {
                    "command": name, "status": "unavailable",
                    "output": f"{args[0]} est absent du PATH."
                }
            args[0] = executable
        if name == "python_tests":
            if (WORKSPACE_DIR / "tests").is_dir():
                working_directory = WORKSPACE_DIR
            elif (ROOT_DIR / "tests").is_dir():
                working_directory = ROOT_DIR
            else:
                return {
                    "command": name, "status": "unavailable",
                    "output": "Aucun dossier tests/ dans le workspace ou l'application."
                }
        result = subprocess.run(
            args, cwd=str(working_directory), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=180,
            shell=False, check=False
        )
        output = (result.stdout + result.stderr).strip()[:12000]
        status = "success" if result.returncode == 0 else "error"
        return {"command": name, "status": status, "return_code": result.returncode, "output": output}
    except subprocess.TimeoutExpired:
        return {"command": name, "status": "timeout", "output": "Durée maximale de 180 secondes dépassée."}
    except OSError as exc:
        return {"command": name, "status": "error", "output": str(exc)}
    finally:
        with _connect() as db:
            db.execute("UPDATE command_plans SET status='used' WHERE id=?", (row["id"],))
