from pathlib import Path
from config import WORKSPACE_DIR

BLOCKED_PARTS = {
    ".git", ".venv", "venv", "__pycache__", "node_modules",
    ".ssh", ".aws", ".azure"
}
BLOCKED_NAMES = {
    ".env", ".env.local", ".env.production", "credentials",
    "secrets.json", "id_rsa", "id_ed25519"
}
BLOCKED_SUFFIXES = {".pem", ".key", ".p12", ".pfx"}


class WorkspaceAccessError(ValueError):
    """Accès refusé à une ressource hors du périmètre autorisé."""


def resolve_workspace_path(relative_path: str = "") -> Path:
    root = WORKSPACE_DIR.resolve()
    candidate = (root / relative_path).resolve()

    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise WorkspaceAccessError("Chemin hors du dossier de travail autorisé.") from exc

    parts = {part.lower() for part in candidate.relative_to(root).parts}
    name = candidate.name.lower()

    if parts.intersection(BLOCKED_PARTS):
        raise WorkspaceAccessError("Ce dossier est protégé et n'est pas accessible.")
    if name in BLOCKED_NAMES or name.startswith(".env") or name.endswith(tuple(BLOCKED_SUFFIXES)):
        raise WorkspaceAccessError("Ce fichier peut contenir des secrets et est protégé.")

    return candidate
