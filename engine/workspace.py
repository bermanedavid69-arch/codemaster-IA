import os
from pathlib import Path
from security import resolve_workspace_path, WorkspaceAccessError

TEXT_SUFFIXES = {
    ".py", ".txt", ".md", ".json", ".yaml", ".yml", ".toml", ".ini",
    ".cfg", ".xml", ".html", ".css", ".js", ".ts", ".kt", ".java",
    ".sql", ".bat", ".cmd", ".ps1", ".gradle", ".properties"
}
MAX_READ_BYTES = 200_000
MAX_SEARCH_FILES = 150


def list_workspace(path: str = "") -> dict:
    target = resolve_workspace_path(path)
    if not target.exists():
        raise FileNotFoundError("Le chemin demandé n'existe pas.")
    if not target.is_dir():
        raise WorkspaceAccessError("Le chemin demandé n'est pas un dossier.")

    entries = []
    for item in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
        try:
            safe = resolve_workspace_path(str(item.relative_to(resolve_workspace_path())))
        except (WorkspaceAccessError, ValueError):
            continue
        entries.append({
            "name": item.name,
            "type": "directory" if item.is_dir() else "file",
            "path": str(item.relative_to(resolve_workspace_path())).replace("\\", "/")
        })
        if len(entries) >= 200:
            break
    return {"path": path, "entries": entries, "truncated": len(entries) >= 200}


def read_workspace_file(path: str) -> dict:
    target = resolve_workspace_path(path)
    if not target.exists() or not target.is_file():
        raise FileNotFoundError("Fichier introuvable.")
    if target.suffix.lower() not in TEXT_SUFFIXES:
        raise WorkspaceAccessError("Type de fichier non autorisé en lecture texte.")
    size = target.stat().st_size
    if size > MAX_READ_BYTES:
        raise WorkspaceAccessError(f"Fichier trop volumineux ({size} octets). Limite : {MAX_READ_BYTES}.")
    content = target.read_text(encoding="utf-8", errors="replace")
    return {"path": path, "content": content, "bytes": size}


def search_workspace(query: str, path: str = "") -> dict:
    query = query.strip()
    if not query:
        raise ValueError("La recherche ne peut pas être vide.")
    root = resolve_workspace_path(path)
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError("Dossier de recherche introuvable.")

    matches = []
    scanned = 0
    for current, dirs, filenames in os.walk(root):
        dirs[:] = [d for d in dirs if d.lower() not in {
            ".git", ".venv", "venv", "__pycache__", "node_modules"
        }]
        for filename in filenames:
            file_path = Path(current) / filename
            if file_path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            try:
                safe_path = resolve_workspace_path(str(file_path.relative_to(resolve_workspace_path())))
                if safe_path.stat().st_size > MAX_READ_BYTES:
                    continue
                lines = safe_path.read_text(encoding="utf-8", errors="replace").splitlines()
            except (OSError, WorkspaceAccessError):
                continue
            scanned += 1
            for line_number, line in enumerate(lines, 1):
                if query.casefold() in line.casefold():
                    matches.append({
                        "path": str(safe_path.relative_to(resolve_workspace_path())).replace("\\", "/"),
                        "line": line_number,
                        "text": line[:500]
                    })
                    if len(matches) >= 100:
                        return {"query": query, "matches": matches, "files_scanned": scanned, "truncated": True}
            if scanned >= MAX_SEARCH_FILES:
                return {"query": query, "matches": matches, "files_scanned": scanned, "truncated": True}
    return {"query": query, "matches": matches, "files_scanned": scanned, "truncated": False}
