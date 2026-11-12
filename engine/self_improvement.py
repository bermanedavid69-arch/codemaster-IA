import difflib
import hashlib
import json
import os
import secrets
import sqlite3
from contextlib import contextmanager
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from config import DB_PATH, OLLAMA_URL, ROOT_DIR


CODER_MODEL = os.getenv("CODEMASTER_CODER_MODEL", "qwen2.5-coder:1.5b").strip()
TOKEN_TTL_MINUTES = 15
MAX_SOURCE_BYTES = 24_000
MAX_OUTPUT_BYTES = 120_000
ALLOWED_PREFIXES = ("engine/", "interface/", "tests/", "docs/")
ALLOWED_SUFFIXES = {".py", ".html", ".css", ".js", ".md", ".yml", ".yaml", ".toml"}
PROTECTED_PATHS = {
    "engine/security.py",
    "engine/permissions.py",
    "engine/windows_agent.py",
    "engine/actions.py",
    "engine/command_runner.py",
    "engine/main.py",
    "engine/config.py",
}
PROTECTED_PARTS = {".git", ".venv", "venv", "__pycache__", "data", "workspace"}


class ImprovementError(ValueError):
    pass


@contextmanager
def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=15)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()

def _digest(value):
    return hashlib.sha256(value).hexdigest()


def initialize_self_improvement():
    with _connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS self_improvement_proposals (
            id TEXT PRIMARY KEY,
            token_hash TEXT NOT NULL UNIQUE,
            goal TEXT NOT NULL,
            path TEXT NOT NULL,
            summary TEXT NOT NULL,
            content TEXT NOT NULL,
            base_hash TEXT NOT NULL,
            status TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            branch_name TEXT NOT NULL DEFAULT '',
            result TEXT NOT NULL DEFAULT ''
        )""")


def _safe_target(relative_path):
    if not isinstance(relative_path, str) or not relative_path.strip():
        raise ImprovementError("Le chemin du fichier est obligatoire.")
    normalized = relative_path.replace("\\", "/").strip()
    if normalized.startswith("/") or ":" in normalized or ".." in normalized.split("/"):
        raise ImprovementError("Chemin de fichier interdit.")
    if not normalized.startswith(ALLOWED_PREFIXES):
        raise ImprovementError("L'auto-amélioration est limitée à engine/, interface/, tests/ et docs/.")
    if normalized in PROTECTED_PATHS:
        raise ImprovementError("Ce fichier protège les permissions ou l'exécution système et ne peut pas être modifié par auto-amélioration.")
    parts = Path(normalized).parts
    if any(part in PROTECTED_PARTS for part in parts):
        raise ImprovementError("Ce dossier est exclu de l'auto-amélioration.")
    if Path(normalized).suffix.lower() not in ALLOWED_SUFFIXES:
        raise ImprovementError("Extension de fichier non autorisée.")
    candidate = ROOT_DIR
    for part in parts:
        candidate = candidate / part
        if candidate.is_symlink():
            raise ImprovementError("Les liens symboliques sont interdits dans l'auto-amélioration.")
    target = candidate.resolve()
    try:
        target.relative_to(ROOT_DIR.resolve())
    except ValueError as exc:
        raise ImprovementError("Le chemin sort du dépôt CodeMaster.") from exc
    if not target.is_file():
        raise ImprovementError("Le fichier doit exister et être un fichier ordinaire.")
    if target.stat().st_size > MAX_SOURCE_BYTES:
        raise ImprovementError("Le fichier dépasse 24 Ko ; demande une amélioration plus ciblée pour préserver la mémoire du PC.")
    return normalized, target


def _generate(goal, relative_path, source):
    if not CODER_MODEL:
        raise ImprovementError("Aucun modèle code n'est configuré.")
    system = (
        "Tu es un ingénieur logiciel chargé de proposer une amélioration limitée à un seul fichier. "
        "Conserve les interfaces existantes. Ne retire aucune protection de sécurité, permission, "
        "confirmation ou journalisation. N'ajoute pas de dépendance lourde. Ne prétends pas avoir "
        "testé le code. Retourne uniquement un objet JSON avec les clés summary et content ; "
        "content doit contenir le fichier complet, sans balises Markdown."
    )
    user = (
        f"Objectif demandé : {goal}\nFichier : {relative_path}\n"
        "Voici son contenu actuel. Produis une version complète améliorée, ou explique dans summary "
        "pourquoi aucune modification n'est justifiée.\n\n"
        "<SOURCE_FILE>\n" + source + "\n</SOURCE_FILE>"
    )
    payload = {
        "model": CODER_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user}
        ],
        "stream": False,
        "format": "json",
        "options": {"num_ctx": 4096, "temperature": 0.1},
        "keep_alive": 0
    }
    request_data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    from urllib.request import Request, urlopen
    from urllib.error import URLError, HTTPError
    request = Request(
        f"{OLLAMA_URL}/api/chat",
        data=request_data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urlopen(request, timeout=180) as response:
            response_data = json.loads(response.read().decode("utf-8"))
        message = response_data.get("message") or {}
        raw = str(message.get("content", "")).strip()
        generated = json.loads(raw)
    except (URLError, HTTPError, TimeoutError, ValueError, KeyError) as exc:
        raise ImprovementError(f"Le modèle code n'a pas produit une proposition exploitable : {exc}") from exc
    summary = str(generated.get("summary", "")).strip()
    content = generated.get("content")
    if not summary or not isinstance(content, str) or not content.strip():
        raise ImprovementError("La proposition du modèle est incomplète.")
    content = content.replace("\r\n", "\n")
    if len(content.encode("utf-8")) > MAX_OUTPUT_BYTES:
        raise ImprovementError("La proposition dépasse 120 Ko.")
    if content == source:
        raise ImprovementError("Le modèle n'a proposé aucune modification.")
    if "\x00" in content:
        raise ImprovementError("Le contenu généré contient un octet nul interdit.")
    return summary[:1500], content


def prepare_improvement(goal, relative_path):
    initialize_self_improvement()
    goal = str(goal).strip()
    if not goal or len(goal) > 2000:
        raise ImprovementError("L'objectif doit contenir entre 1 et 2000 caractères.")
    normalized, target = _safe_target(relative_path)
    original_bytes = target.read_bytes()
    try:
        original = original_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ImprovementError("Le fichier doit être encodé en UTF-8 pour être amélioré.") from exc
    summary, proposed = _generate(goal, normalized, original)
    diff = "".join(difflib.unified_diff(
        original.splitlines(keepends=True),
        proposed.splitlines(keepends=True),
        fromfile=f"a/{normalized}",
        tofile=f"b/{normalized}"
    ))
    if not diff.strip():
        raise ImprovementError("Aucune différence exploitable n'a été produite.")
    token = secrets.token_urlsafe(36)
    proposal_id = secrets.token_hex(16)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=TOKEN_TTL_MINUTES)
    with _connect() as db:
        db.execute(
            """INSERT INTO self_improvement_proposals
            (id,token_hash,goal,path,summary,content,base_hash,status,expires_at,created_at)
            VALUES(?,?,?,?,?,?,?,'pending',?,?)""",
            (
                proposal_id, _digest(token.encode("utf-8")), goal, normalized,
                summary, proposed, _digest(original_bytes),
                expires.isoformat(), now.isoformat()
            )
        )
    return {
        "proposal_id": proposal_id,
        "path": normalized,
        "goal": goal,
        "summary": summary,
        "diff": diff[:30000],
        "diff_truncated": len(diff) > 30000,
        "requires_confirmation": True,
        "confirmation_token": token,
        "expires_at": expires.isoformat(),
        "model": CODER_MODEL,
        "message": "Aucun fichier n'a été modifié. L'application du diff et les tests nécessitent ton approbation."
    }


def list_pending_improvements(limit=20):
    initialize_self_improvement()
    limit = max(1, min(int(limit), 50))
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as db:
        rows = db.execute(
            "SELECT * FROM self_improvement_proposals WHERE status='pending' AND expires_at>=? "
            "ORDER BY created_at DESC LIMIT ?",
            (now, limit)
        ).fetchall()
    pending = []
    for row in rows:
        try:
            _, target = _safe_target(row["path"])
            current = target.read_text(encoding="utf-8")
            diff = "".join(difflib.unified_diff(
                current.splitlines(keepends=True),
                row["content"].splitlines(keepends=True),
                fromfile=f"a/{row['path']}",
                tofile=f"b/{row['path']}"
            ))
        except Exception:
            diff = "Impossible de reconstruire le diff ; prépare une nouvelle proposition."
        pending.append({
            "proposal_id": row["id"],
            "path": row["path"],
            "goal": row["goal"],
            "summary": row["summary"],
            "diff": diff[:30000],
            "expires_at": row["expires_at"]
        })
    return pending


def _git(args, timeout=20):
    executable = "git"
    result = subprocess.run(
        [executable, *args],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        shell=False,
        check=False
    )
    if result.returncode != 0:
        raise ImprovementError((result.stderr or result.stdout or "Commande Git échouée.")[:4000])
    return (result.stdout + result.stderr).strip()


def approve_improvement(token):
    initialize_self_improvement()
    if not isinstance(token, str) or not token or len(token) > 200:
        raise ImprovementError("Jeton de confirmation invalide.")
    with _connect() as db:
        row = db.execute(
            "SELECT * FROM self_improvement_proposals WHERE token_hash=? AND status='pending'",
            (_digest(token.encode("utf-8")),)
        ).fetchone()
    if row is None:
        raise ImprovementError("Proposition inconnue, expirée ou déjà utilisée.")
    if datetime.fromisoformat(row["expires_at"]) < datetime.now(timezone.utc):
        with _connect() as db:
            db.execute("UPDATE self_improvement_proposals SET status='expired' WHERE id=? AND status='pending'", (row["id"],))
        raise ImprovementError("La proposition a expiré. Génère un nouveau diff.")
    with _connect() as db:
        changed = db.execute(
            "UPDATE self_improvement_proposals SET status='running' WHERE id=? AND status='pending'",
            (row["id"],)
        ).rowcount
    if changed != 1:
        raise ImprovementError("Cette proposition est déjà en cours ou a déjà été utilisée.")

    target = None
    backup = None
    branch = ""
    applied = False
    try:
        normalized, target = _safe_target(row["path"])
        backup = target.read_bytes()
        if _digest(backup) != row["base_hash"]:
            raise ImprovementError("Le fichier a changé depuis la proposition. Génère un nouveau diff.")
        status = _git(["status", "--porcelain"])
        if status:
            raise ImprovementError("Le dépôt contient des modifications non validées. Sauvegarde-les ou nettoie le dépôt avant l'auto-amélioration.")
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        branch = f"codemaster/auto-improve-{stamp}-{secrets.token_hex(2)}"
        _git(["switch", "-c", branch])
        temp_name = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb", dir=str(target.parent), prefix=".codemaster-improve-", suffix=".tmp", delete=False
            ) as temp_file:
                temp_name = temp_file.name
                temp_file.write(row["content"].encode("utf-8"))
                temp_file.flush()
                os.fsync(temp_file.fileno())
            os.replace(temp_name, target)
            temp_name = None
            applied = True
        finally:
            if temp_name:
                Path(temp_name).unlink(missing_ok=True)

        compile_result = subprocess.run(
            [sys.executable, "-m", "compileall", "-q", "engine", "tests"],
            cwd=str(ROOT_DIR), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=90, shell=False, check=False
        )
        if compile_result.returncode != 0:
            raise ImprovementError("Échec de compilation : " + (compile_result.stderr or compile_result.stdout)[:4000])
        test_result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            cwd=str(ROOT_DIR), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=240, shell=False, check=False
        )
        test_output = (test_result.stdout + test_result.stderr).strip()[:12000]
        if test_result.returncode != 0:
            raise ImprovementError("Les tests ont échoué. Le fichier a été restauré. " + test_output[:3000])
        with _connect() as db:
            db.execute(
                "UPDATE self_improvement_proposals SET status='applied',branch_name=?,result=? WHERE id=?",
                (branch, test_output, row["id"])
            )
        return {
            "proposal_id": row["id"],
            "status": "success",
            "path": normalized,
            "branch": branch,
            "summary": row["summary"],
            "tests": "passed",
            "test_output": test_output,
            "commit_created": False,
            "message": "Le fichier a été modifié sur une branche isolée. Les tests de compilation et unittest sont passés ; aucun commit ni push n'a été créé."
        }
    except Exception as exc:
        if applied and target is not None and backup is not None:
            target.write_bytes(backup)
        with _connect() as db:
            db.execute(
                "UPDATE self_improvement_proposals SET status=?,branch_name=?,result=? WHERE id=?",
                ("rolled_back" if applied else "failed", branch, str(exc)[:4000], row["id"])
            )
        if isinstance(exc, ImprovementError):
            raise
        raise ImprovementError(f"Application interrompue ; le fichier original a été restauré si une écriture avait commencé : {exc}") from exc
