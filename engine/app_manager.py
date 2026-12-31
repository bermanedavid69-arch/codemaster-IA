import hashlib
import os
import sys
from pathlib import Path


MAX_SHORTCUTS_SCANNED = 600
MAX_RESULTS = 150


def _start_menu_roots():
    roots = []
    for value in (
        os.environ.get("APPDATA", ""),
        os.environ.get("PROGRAMDATA", "")
    ):
        if value:
            root = Path(value) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
            if root.is_dir():
                roots.append(root.resolve())
    return roots


def list_installed_apps():
    if sys.platform != "win32":
        raise RuntimeError("La liste des applications du menu Démarrer est disponible uniquement sous Windows.")
    results = []
    scanned = 0
    seen = set()
    for root in _start_menu_roots():
        for current, dirs, files in os.walk(root):
            dirs[:] = [name for name in dirs if name.casefold() not in {"startup", "uninstall"}]
            for filename in files:
                if not filename.casefold().endswith(".lnk"):
                    continue
                shortcut = (Path(current) / filename).resolve()
                try:
                    relative = shortcut.relative_to(root).as_posix()
                except ValueError:
                    continue
                app_id = hashlib.sha256(relative.casefold().encode("utf-8")).hexdigest()[:24]
                if app_id in seen:
                    continue
                seen.add(app_id)
                results.append({
                    "app_id": app_id,
                    "name": Path(filename).stem[:160],
                    "category": str(Path(relative).parent)[:160] if "/" in relative else "Applications"
                })
                scanned += 1
                if scanned >= MAX_SHORTCUTS_SCANNED or len(results) >= MAX_RESULTS:
                    return {"status": "ok", "applications": results, "truncated": True}
    results.sort(key=lambda item: item["name"].casefold())
    return {"status": "ok", "applications": results, "truncated": False}


def resolve_installed_app(app_id):
    if not isinstance(app_id, str) or len(app_id) != 24:
        raise ValueError("Identifiant d'application invalide.")
    wanted = app_id.casefold()
    for root in _start_menu_roots():
        for current, dirs, files in os.walk(root):
            dirs[:] = [name for name in dirs if name.casefold() not in {"startup", "uninstall"}]
            for filename in files:
                if not filename.casefold().endswith(".lnk"):
                    continue
                shortcut = (Path(current) / filename).resolve()
                try:
                    relative = shortcut.relative_to(root).as_posix()
                except ValueError:
                    continue
                candidate_id = hashlib.sha256(relative.casefold().encode("utf-8")).hexdigest()[:24]
                if candidate_id == wanted and shortcut.is_file():
                    return shortcut, Path(filename).stem
    raise ValueError("Cette application n'existe plus dans le menu Démarrer.")
