import ctypes
from ctypes import wintypes
import hashlib
import json
import os
import re
import secrets
import shutil
import sqlite3
from contextlib import contextmanager
import subprocess
import sys
import webbrowser
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

from config import DB_PATH, ROOT_DIR, WORKSPACE_DIR
from security import resolve_workspace_path
from process_manager import list_processes
from app_manager import resolve_installed_app

TOKEN_TTL_MINUTES = 5
APP_IDS = {"notepad", "calculator", "explorer", "settings"}
PACKAGE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{1,119}$")
MAX_COPY_BYTES = 20 * 1024 * 1024
HOTKEYS = {
    "ctrl+l": (0x11, 0x4C), "ctrl+s": (0x11, 0x53),
    "ctrl+c": (0x11, 0x43), "ctrl+v": (0x11, 0x56),
    "ctrl+a": (0x11, 0x41), "ctrl+f": (0x11, 0x46),
    "alt+tab": (0x12, 0x09), "esc": (0x1B,),
    "enter": (0x0D,), "tab": (0x09,)
}


def _window_context():
    if sys.platform != "win32":
        raise ValueError("Le contrôle graphique est disponible uniquement sous Windows.")
    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        raise ValueError("Aucune fenêtre active détectée.")
    length = user32.GetWindowTextLengthW(hwnd)
    buffer = ctypes.create_unicode_buffer(min(max(length + 1, 2), 1024))
    user32.GetWindowTextW(hwnd, buffer, len(buffer))
    width, height = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    return {"hwnd": int(hwnd), "title": buffer.value[:500], "width": width, "height": height}


def _uia_window(context):
    try:
        from pywinauto import Desktop
    except ImportError as exc:
        raise ValueError("Le module d'automatisation UI n'est pas installé. Utilise requirements-windows.txt après approbation.") from exc
    return Desktop(backend="uia").window(handle=context["hwnd"])


def inspect_active_window():
    context = _window_context()
    return {"title": context["title"], "screen_width": context["width"], "screen_height": context["height"]}


def inspect_open_windows():
    if sys.platform != "win32":
        raise ValueError("L'inspection des fenêtres est disponible uniquement sous Windows.")
    user32 = ctypes.windll.user32
    windows = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def collect(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buffer = ctypes.create_unicode_buffer(min(length + 1, 1024))
        user32.GetWindowTextW(hwnd, buffer, len(buffer))
        title = buffer.value.strip()
        if title:
            process_id = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
            windows.append({
                "hwnd": int(hwnd),
                "title": title[:300],
                "process_id": int(process_id.value)
            })
        return len(windows) < 60

    callback = callback_type(collect)
    user32.EnumWindows(callback, 0)
    return {"windows": windows[:60], "count": len(windows[:60])}


def inspect_active_window_controls():
    context = _window_context()
    window = _uia_window(context)
    controls = []
    for item in window.descendants()[:100]:
        info = item.element_info
        rect = info.rectangle
        name = (info.name or "").strip()
        if not name and not info.automation_id:
            continue
        controls.append({
            "name": name[:160],
            "control_type": info.control_type,
            "automation_id": (info.automation_id or "")[:100],
            "rectangle": {"left": rect.left, "top": rect.top, "right": rect.right, "bottom": rect.bottom},
            "enabled": bool(info.enabled),
            "visible": bool(info.visible)
        })
    return {"window": context["title"], "controls": controls, "count": len(controls)}


def _find_unique_control(context, name, control_type):
    window = _uia_window(context)
    matches = [
        item for item in window.descendants()
        if (item.element_info.name or "").strip() == name
        and item.element_info.control_type == control_type
        and item.element_info.enabled
        and item.element_info.visible
    ]
    if len(matches) != 1:
        raise ValueError("Le contrôle demandé est absent ou ambigu dans la fenêtre active.")
    return matches[0]


def _ensure_same_window(expected):
    current = _window_context()
    if current["hwnd"] != expected["hwnd"] or current["title"] != expected["title"]:
        raise ValueError("La fenêtre active a changé depuis la prévisualisation. Prépare une nouvelle action.")
    return current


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

def initialize_windows_agent():
    with _connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS windows_action_plans (
            id TEXT PRIMARY KEY,
            token_hash TEXT NOT NULL UNIQUE,
            action_type TEXT NOT NULL,
            arguments TEXT NOT NULL,
            description TEXT NOT NULL,
            risk TEXT NOT NULL,
            status TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            completed_at TEXT,
            result TEXT NOT NULL DEFAULT ''
        )""")


def _send_to_recycle_bin(target):
    if sys.platform != "win32":
        raise ValueError("La Corbeille Windows est disponible uniquement sous Windows.")

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [
            ("hwnd", wintypes.HWND),
            ("wFunc", wintypes.UINT),
            ("pFrom", wintypes.LPCWSTR),
            ("pTo", wintypes.LPCWSTR),
            ("fFlags", wintypes.WORD),
            ("fAnyOperationsAborted", wintypes.BOOL),
            ("hNameMappings", wintypes.LPVOID),
            ("lpszProgressTitle", wintypes.LPCWSTR),
        ]

    operation = SHFILEOPSTRUCTW()
    operation.hwnd = None
    operation.wFunc = 3
    source_buffer = ctypes.create_unicode_buffer(str(target) + "\\0\\0")
    operation.pFrom = ctypes.cast(source_buffer, wintypes.LPCWSTR)
    operation.pTo = None
    operation.fFlags = 0x0040 | 0x0010 | 0x0004 | 0x0400
    operation.fAnyOperationsAborted = False
    operation.hNameMappings = None
    operation.lpszProgressTitle = None
    result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operation))
    if result != 0 or operation.fAnyOperationsAborted:
        raise OSError(f"Windows n'a pas déplacé l'élément dans la Corbeille (code {result}).")
    return {"status": "success", "recycle_bin": True, "path": str(target)}


def _hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _validate(action_type, arguments):
    if not isinstance(arguments, dict):
        raise ValueError("Les paramètres de l'action doivent être un objet.")

    if action_type == "launch_installed_app":
        app_id = arguments.get("app_id", "")
        if not isinstance(app_id, str) or len(app_id) != 24:
            raise ValueError("Identifiant d'application invalide.")
        shortcut, name = resolve_installed_app(app_id)
        return {"app_id": app_id, "app_name": name}, f"Ouvrir l'application « {name} » depuis le menu Démarrer Windows.", "sensitive"

    if action_type == "launch_app":
        app = arguments.get("app")
        if not isinstance(app, str) or app not in APP_IDS:
            raise ValueError("Application non autorisée. Applications disponibles : " + ", ".join(sorted(APP_IDS)))
        descriptions = {
            "notepad": "Ouvrir le Bloc-notes Windows.",
            "calculator": "Ouvrir la Calculatrice Windows.",
            "explorer": "Ouvrir l'Explorateur de fichiers dans le workspace CodeMaster.",
            "settings": "Ouvrir les Paramètres Windows."
        }
        return {"app": app}, descriptions[app], "reversible"

    if action_type == "open_url":
        url = arguments.get("url", "")
        if not isinstance(url, str) or len(url) > 2000:
            raise ValueError("Adresse Web invalide.")
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Seules les adresses HTTP et HTTPS valides sont autorisées.")
        return {"url": url}, "Ouvrir cette adresse dans le navigateur : " + url, "reversible"

    if action_type == "create_folder":
        relative = arguments.get("path", "")
        if not isinstance(relative, str) or not relative.strip():
            raise ValueError("Le chemin du nouveau dossier est obligatoire.")
        target = resolve_workspace_path(relative)
        if target.exists():
            raise ValueError("Le dossier ou fichier existe déjà. Aucun écrasement n'est autorisé.")
        if not target.parent.is_dir():
            raise ValueError("Le dossier parent doit déjà exister.")
        return {"path": relative}, "Créer le dossier dans le workspace : " + relative, "reversible"

    if action_type == "copy_file":
        source = arguments.get("source", "")
        destination = arguments.get("destination", "")
        if not isinstance(source, str) or not isinstance(destination, str) or not source or not destination:
            raise ValueError("Les chemins source et destination sont obligatoires.")
        src = resolve_workspace_path(source)
        dst = resolve_workspace_path(destination)
        if not src.is_file() or src.is_symlink():
            raise ValueError("La source doit être un fichier ordinaire du workspace.")
        if src.stat().st_size > MAX_COPY_BYTES:
            raise ValueError("Le fichier dépasse la limite de copie de 20 Mo.")
        if dst.exists() or not dst.parent.is_dir():
            raise ValueError("La destination existe déjà ou son dossier parent est absent.")
        return {"source": source, "destination": destination}, f"Copier {source} vers {destination}. Aucun fichier existant ne sera écrasé.", "reversible"

    if action_type in {"move_file", "rename_file"}:
        source = arguments.get("source", "")
        destination = arguments.get("destination", "")
        if not isinstance(source, str) or not isinstance(destination, str) or not source or not destination:
            raise ValueError("Les chemins source et destination sont obligatoires.")
        src = resolve_workspace_path(source)
        dst = resolve_workspace_path(destination)
        if not src.is_file() or src.is_symlink():
            raise ValueError("La source doit être un fichier ordinaire du workspace.")
        if dst.exists() or not dst.parent.is_dir():
            raise ValueError("La destination existe déjà ou son dossier parent est absent.")
        if action_type == "rename_file" and src.parent != dst.parent:
            raise ValueError("Le renommage doit rester dans le même dossier. Utilise déplacer pour changer de dossier.")
        label = "Renommer" if action_type == "rename_file" else "Déplacer"
        return {"source": source, "destination": destination}, f"{label} le fichier « {source} » vers « {destination} » dans le workspace.", "sensitive"

    if action_type == "delete_item":
        relative = arguments.get("path", "")
        if not isinstance(relative, str) or not relative.strip():
            raise ValueError("Le chemin à supprimer est obligatoire.")
        candidate = WORKSPACE_DIR / relative
        if candidate.is_symlink():
            raise ValueError("Les liens symboliques ne peuvent pas être supprimés par CodeMaster.")
        target = resolve_workspace_path(relative)
        if target == WORKSPACE_DIR.resolve() or not target.exists() or not (target.is_file() or target.is_dir()):
            raise ValueError("La cible doit être un fichier ou un dossier existant dans le workspace.")
        kind = "dossier" if target.is_dir() else "fichier"
        return {"path": relative, "kind": kind}, f"Déplacer le {kind} « {relative} » dans la Corbeille Windows. La restauration restera possible depuis la Corbeille.", "sensitive"

    if action_type == "open_file":
        relative = arguments.get("path", "")
        if not isinstance(relative, str) or not relative:
            raise ValueError("Le chemin du fichier est obligatoire.")
        target = resolve_workspace_path(relative)
        allowed_extensions = {".txt", ".md", ".json", ".csv", ".pdf", ".docx", ".xlsx", ".pptx", ".png", ".jpg", ".jpeg"}
        if not target.is_file() or target.is_symlink() or target.suffix.lower() not in allowed_extensions:
            raise ValueError("Seuls les documents et images ordinaires du workspace peuvent être ouverts.")
        return {"path": relative}, f"Ouvrir le fichier « {relative} » avec son application Windows par défaut.", "sensitive"

    if action_type == "close_window":
        hwnd = arguments.get("hwnd")
        title = arguments.get("title")
        process_id = arguments.get("process_id")
        if isinstance(hwnd, bool) or not isinstance(hwnd, int) or hwnd <= 0:
            raise ValueError("Identifiant de fenêtre invalide.")
        if isinstance(process_id, bool) or not isinstance(process_id, int) or process_id <= 0:
            raise ValueError("Identifiant de processus invalide.")
        if not isinstance(title, str) or not title.strip() or len(title) > 300:
            raise ValueError("Titre de fenêtre invalide.")
        current = next(
            (item for item in inspect_open_windows()["windows"] if item["hwnd"] == hwnd),
            None
        )
        if not current or current["title"] != title or current["process_id"] != process_id:
            raise ValueError("La fenêtre n'existe plus ou ses informations ont changé.")
        if process_id == os.getpid():
            raise ValueError("CodeMaster ne peut pas fermer son propre processus.")
        process = next(
            (item for item in list_processes()["processes"] if item["pid"] == process_id),
            None
        )
        if process is None:
            raise ValueError("Le processus associé à cette fenêtre n'est plus disponible.")
        protected = {
            "system", "system idle process", "registry", "smss.exe", "csrss.exe",
            "wininit.exe", "services.exe", "lsass.exe", "svchost.exe", "winlogon.exe"
        }
        if process["name"].casefold() in protected:
            raise ValueError("Ce processus Windows essentiel ne peut pas être fermé par CodeMaster.")
        safe = {"hwnd": hwnd, "title": title, "process_id": process_id}
        return safe, f"Demander la fermeture de la fenêtre « {title} » (PID {process_id}). L'application peut afficher une demande d'enregistrement.", "sensitive"

    if action_type == "gui_click_control":
        context = _window_context()
        name = arguments.get("control_name", "")
        control_type = arguments.get("control_type", "Button")
        allowed_types = {"Button", "MenuItem", "TabItem", "CheckBox", "RadioButton"}
        if not isinstance(name, str) or not name.strip() or len(name) > 160 or control_type not in allowed_types:
            raise ValueError("Nom ou type de contrôle invalide.")
        _find_unique_control(context, name, control_type)
        safe = {"control_name": name.strip(), "control_type": control_type, "window": context}
        return safe, f"Cliquer sur « {name} » ({control_type}) dans « {context['title']} ».", "sensitive"

    if action_type == "gui_set_control_text":
        context = _window_context()
        name = arguments.get("control_name", "")
        value = arguments.get("text", "")
        if not isinstance(name, str) or not name.strip() or len(name) > 160:
            raise ValueError("Nom de champ invalide.")
        if not isinstance(value, str) or not value or len(value) > 500:
            raise ValueError("Le texte doit contenir entre 1 et 500 caractères.")
        _find_unique_control(context, name.strip(), "Edit")
        safe = {"control_name": name.strip(), "text": value, "window": context}
        return safe, f"Saisir le texte dans le champ « {name} » de « {context['title']} » :\\n{value}", "sensitive"

    if action_type == "gui_click":
        context = _window_context()
        x, y = arguments.get("x"), arguments.get("y")
        if isinstance(x, bool) or isinstance(y, bool) or not isinstance(x, int) or not isinstance(y, int):
            raise ValueError("Les coordonnées du clic doivent être des entiers.")
        if x < 0 or y < 0 or x >= context["width"] or y >= context["height"]:
            raise ValueError("Les coordonnées sont hors de l'écran.")
        safe = {"x": x, "y": y, "window": context}
        return safe, f"Cliquer à l'écran en x={x}, y={y} dans la fenêtre « {context['title']} ».", "sensitive"

    if action_type == "gui_type_text":
        context = _window_context()
        value = arguments.get("text", "")
        if not isinstance(value, str) or not value or len(value) > 500:
            raise ValueError("Le texte doit contenir entre 1 et 500 caractères.")
        if any(ord(char) < 32 and char not in "\\n\\t" for char in value):
            raise ValueError("Le texte contient des caractères de contrôle interdits.")
        safe = {"text": value, "window": context}
        return safe, f"Saisir ce texte dans la fenêtre « {context['title']} » :\\n{value}", "sensitive"

    if action_type == "gui_hotkey":
        context = _window_context()
        hotkey = arguments.get("hotkey", "")
        if not isinstance(hotkey, str) or hotkey.lower() not in HOTKEYS:
            raise ValueError("Raccourci non autorisé.")
        safe = {"hotkey": hotkey.lower(), "window": context}
        return safe, f"Envoyer le raccourci {hotkey.lower()} à la fenêtre « {context['title']} ».", "sensitive"

    if action_type == "install_winget":
        package_id = arguments.get("package_id", "")
        if not isinstance(package_id, str) or not PACKAGE_ID.fullmatch(package_id):
            raise ValueError("Identifiant de paquet winget invalide.")
        if not shutil.which("winget"):
            raise ValueError("winget est introuvable. Installe App Installer depuis Microsoft Store.")
        return {"package_id": package_id}, f"Installer le paquet Windows « {package_id} » avec winget. L'installateur pourra modifier Windows.", "sensitive"

    if action_type == "run_workspace_tests":
        if (WORKSPACE_DIR / "tests").is_dir():
            location = "workspace"
        elif (ROOT_DIR / "tests").is_dir():
            location = "application"
        else:
            raise ValueError("Aucun dossier tests/ disponible dans le workspace ou l'application.")
        return {"location": location}, "Exécuter les tests Python du " + ("workspace" if location == "workspace" else "projet CodeMaster") + " avec l'interpréteur local.", "sensitive"

    raise ValueError("Type d'action Windows non autorisé.")


def prepare_action(action_type, arguments):
    initialize_windows_agent()
    safe_args, description, risk = _validate(action_type, arguments)
    token = secrets.token_urlsafe(36)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=TOKEN_TTL_MINUTES)
    plan_id = str(uuid4())
    with _connect() as db:
        db.execute(
            """INSERT INTO windows_action_plans
            (id,token_hash,action_type,arguments,description,risk,status,expires_at,created_at)
            VALUES(?,?,?,?,?,?,'pending',?,?)""",
            (plan_id, _hash(token), action_type, json.dumps(safe_args), description,
             risk, expires.isoformat(), now.isoformat())
        )
    return {
        "plan_id": plan_id,
        "action_type": action_type,
        "description": description,
        "risk": risk,
        "requires_confirmation": True,
        "confirmation_token": token,
        "expires_at": expires.isoformat(),
        "status": "pending"
    }


def list_pending_actions(limit=30):
    initialize_windows_agent()
    limit = max(1, min(int(limit), 100))
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as db:
        db.execute(
            "UPDATE windows_action_plans SET status='expired' WHERE status='pending' AND expires_at<?",
            (now,)
        )
        rows = db.execute(
            """SELECT id,action_type,description,risk,status,expires_at,created_at
            FROM windows_action_plans WHERE status='pending'
            ORDER BY created_at DESC LIMIT ?""", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def _execute(action_type, arguments):
    if action_type == "close_window":
        hwnd = arguments["hwnd"]
        current = next(
            (item for item in inspect_open_windows()["windows"] if item["hwnd"] == hwnd),
            None
        )
        if not current or current["title"] != arguments["title"] or current["process_id"] != arguments["process_id"]:
            raise ValueError("La fenêtre a changé depuis l'approbation. Aucune fermeture envoyée.")
        if current["process_id"] == os.getpid():
            raise ValueError("CodeMaster ne peut pas fermer son propre processus.")
        process = next(
            (item for item in list_processes()["processes"] if item["pid"] == current["process_id"]),
            None
        )
        protected = {
            "system", "system idle process", "registry", "smss.exe", "csrss.exe",
            "wininit.exe", "services.exe", "lsass.exe", "svchost.exe", "winlogon.exe"
        }
        if process is None or process["name"].casefold() in protected:
            raise ValueError("Le processus a changé ou est protégé. Aucune fermeture envoyée.")
        user32 = ctypes.windll.user32
        sent = user32.PostMessageW(wintypes.HWND(hwnd), 0x0010, 0, 0)
        if not sent:
            raise OSError("Windows n'a pas accepté la demande de fermeture.")
        return {
            "status": "success",
            "message": "Demande WM_CLOSE envoyée. L'application peut demander d'enregistrer les changements.",
            "window": arguments["title"],
            "process_id": arguments["process_id"]
        }

    if action_type == "launch_installed_app":
        shortcut, name = resolve_installed_app(arguments["app_id"])
        os.startfile(str(shortcut))
        return {"status": "success", "message": "Raccourci du menu Démarrer ouvert.", "application": name}

    if action_type == "delete_item":
        candidate = WORKSPACE_DIR / arguments["path"]
        if candidate.is_symlink():
            raise ValueError("La cible est devenue un lien symbolique.")
        target = resolve_workspace_path(arguments["path"])
        if target == WORKSPACE_DIR or not target.exists() or not (target.is_file() or target.is_dir()):
            raise ValueError("La cible a changé depuis l'approbation.")
        return _send_to_recycle_bin(target)

    if action_type in {"move_file", "rename_file"}:
        source = resolve_workspace_path(arguments["source"])
        destination = resolve_workspace_path(arguments["destination"])
        if not source.is_file() or source.is_symlink() or destination.exists() or not destination.parent.is_dir():
            raise ValueError("La source ou la destination a changé depuis l'approbation.")
        if action_type == "rename_file" and source.parent != destination.parent:
            raise ValueError("Le renommage doit rester dans le même dossier.")
        source.rename(destination)
        return {"status": "success", "source": arguments["source"], "destination": arguments["destination"], "message": "Opération effectuée."}

    if action_type == "open_file":
        target = resolve_workspace_path(arguments["path"])
        allowed_extensions = {".txt", ".md", ".json", ".csv", ".pdf", ".docx", ".xlsx", ".pptx", ".png", ".jpg", ".jpeg"}
        if not target.is_file() or target.is_symlink() or target.suffix.lower() not in allowed_extensions:
            raise ValueError("Le fichier n'est plus autorisé ou a changé.")
        os.startfile(str(target))
        return {"status": "success", "path": arguments["path"], "message": "Fichier ouvert avec l'application associée."}

    if action_type == "launch_app":
        app = arguments["app"]
        if app == "notepad":
            subprocess.Popen(["notepad.exe"], shell=False)
        elif app == "calculator":
            subprocess.Popen(["calc.exe"], shell=False)
        elif app == "explorer":
            subprocess.Popen(["explorer.exe", str(WORKSPACE_DIR)], shell=False)
        else:
            subprocess.Popen(["explorer.exe", "ms-settings:"], shell=False)
        return {"status": "success", "message": "Application ouverte."}

    if action_type == "open_url":
        opened = webbrowser.open(arguments["url"], new=2)
        return {"status": "success" if opened else "error", "message": "Demande transmise au navigateur." if opened else "Le navigateur n'a pas confirmé l'ouverture."}

    if action_type == "create_folder":
        target = resolve_workspace_path(arguments["path"])
        if target.exists() or not target.parent.is_dir():
            raise ValueError("La cible a changé depuis l'approbation. Prépare une nouvelle demande.")
        target.mkdir()
        return {"status": "success", "path": arguments["path"], "message": "Dossier créé."}

    if action_type == "copy_file":
        source = resolve_workspace_path(arguments["source"])
        destination = resolve_workspace_path(arguments["destination"])
        if not source.is_file() or source.is_symlink() or destination.exists() or not destination.parent.is_dir():
            raise ValueError("Les fichiers ont changé depuis l'approbation. Prépare une nouvelle demande.")
        if source.stat().st_size > MAX_COPY_BYTES:
            raise ValueError("Le fichier dépasse la limite autorisée.")
        shutil.copy2(source, destination)
        return {"status": "success", "path": arguments["destination"], "message": "Copie effectuée."}

    if action_type == "gui_click_control":
        context = _ensure_same_window(arguments["window"])
        control = _find_unique_control(context, arguments["control_name"], arguments["control_type"])
        control.click_input()
        return {"status": "success", "message": "Contrôle activé.", "control": arguments["control_name"], "window": context["title"]}

    if action_type == "gui_set_control_text":
        context = _ensure_same_window(arguments["window"])
        control = _find_unique_control(context, arguments["control_name"], "Edit")
        control.set_edit_text(arguments["text"])
        return {"status": "success", "message": "Champ renseigné.", "control": arguments["control_name"], "window": context["title"]}

    if action_type == "gui_click":
        context = _ensure_same_window(arguments["window"])
        user32 = ctypes.windll.user32
        user32.SetCursorPos(arguments["x"], arguments["y"])
        user32.mouse_event(0x0002, 0, 0, 0, 0)
        user32.mouse_event(0x0004, 0, 0, 0, 0)
        return {"status": "success", "message": "Clic envoyé à la fenêtre approuvée.", "window": context["title"]}

    if action_type == "gui_type_text":
        context = _ensure_same_window(arguments["window"])
        user32 = ctypes.windll.user32
        encoded = arguments["text"].encode("utf-16-le")
        for index in range(0, len(encoded), 2):
            unit = int.from_bytes(encoded[index:index + 2], "little")
            user32.keybd_event(0, unit, 0x0004, 0)
            user32.keybd_event(0, unit, 0x0004 | 0x0002, 0)
        return {"status": "success", "message": "Texte saisi dans la fenêtre approuvée.", "window": context["title"]}

    if action_type == "gui_hotkey":
        context = _ensure_same_window(arguments["window"])
        user32 = ctypes.windll.user32
        keys = HOTKEYS[arguments["hotkey"]]
        for key in keys:
            user32.keybd_event(key, 0, 0, 0)
        for key in reversed(keys):
            user32.keybd_event(key, 0, 0x0002, 0)
        return {"status": "success", "message": "Raccourci envoyé à la fenêtre approuvée.", "window": context["title"]}

    if action_type == "install_winget":
        executable = shutil.which("winget")
        if not executable:
            raise ValueError("winget est devenu indisponible.")
        args = [
            executable, "install", "--id", arguments["package_id"], "--exact",
            "--silent", "--accept-source-agreements", "--accept-package-agreements"
        ]
        result = subprocess.run(
            args, cwd=str(WORKSPACE_DIR), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=900, shell=False, check=False
        )
        output = (result.stdout + result.stderr).strip()[:12000]
        return {"status": "success" if result.returncode == 0 else "error",
                "return_code": result.returncode, "output": output}

    if action_type == "run_workspace_tests":
        cwd = WORKSPACE_DIR if arguments.get("location") == "workspace" else ROOT_DIR
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            cwd=str(cwd), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=180, shell=False, check=False
        )
        output = (result.stdout + result.stderr).strip()[:12000]
        return {"status": "success" if result.returncode == 0 else "error",
                "return_code": result.returncode, "output": output}

    raise ValueError("Action non autorisée.")


def approve_action(token):
    initialize_windows_agent()
    if not isinstance(token, str) or not token or len(token) > 200:
        raise ValueError("Jeton de confirmation invalide.")
    now = datetime.now(timezone.utc)
    with _connect() as db:
        row = db.execute(
            "SELECT * FROM windows_action_plans WHERE token_hash=?",
            (_hash(token),)
        ).fetchone()
        if row is None or row["status"] != "pending":
            raise ValueError("Demande inconnue, expirée, annulée ou déjà exécutée.")
        if datetime.fromisoformat(row["expires_at"]) < now:
            db.execute("UPDATE windows_action_plans SET status='expired' WHERE id=?", (row["id"],))
            raise ValueError("La demande a expiré. CodeMaster doit en préparer une nouvelle.")
        changed = db.execute(
            "UPDATE windows_action_plans SET status='running' WHERE id=? AND status='pending'",
            (row["id"],)
        ).rowcount
        if changed != 1:
            raise ValueError("Cette demande a déjà été traitée.")

    try:
        result = _execute(row["action_type"], json.loads(row["arguments"]))
        status = "completed" if result.get("status") == "success" else "failed"
    except Exception as exc:
        result = {"status": "failed", "message": str(exc)}
        status = "failed"

    with _connect() as db:
        db.execute(
            "UPDATE windows_action_plans SET status=?,completed_at=?,result=? WHERE id=?",
            (status, datetime.now(timezone.utc).isoformat(),
             json.dumps(result, ensure_ascii=False), row["id"])
        )
    return {"plan_id": row["id"], "action_type": row["action_type"],
            "status": status, "result": result}


def reject_action(plan_id):
    initialize_windows_agent()
    with _connect() as db:
        changed = db.execute(
            "UPDATE windows_action_plans SET status='rejected' WHERE id=? AND status='pending'",
            (plan_id,)
        ).rowcount
    if changed != 1:
        raise ValueError("Demande introuvable ou déjà traitée.")
    return {"plan_id": plan_id, "status": "rejected"}
