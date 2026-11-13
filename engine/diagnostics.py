from __future__ import annotations

import platform
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path


def _ollama_status() -> dict:
    request = urllib.request.Request(
        "http://127.0.0.1:11434/api/tags",
        headers={"Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=2) as response:
            import json
            payload = json.loads(response.read(1_000_000).decode("utf-8"))
            models = [
                item.get("name")
                for item in payload.get("models", [])
                if isinstance(item, dict) and item.get("name")
            ]
            return {"reachable": True, "models": models}
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return {"reachable": False, "models": []}


def local_system_diagnostics() -> dict:
    root = Path.cwd().anchor or str(Path.home().anchor)
    try:
        disk = shutil.disk_usage(root or str(Path.home()))
        disk_info = {
            "total_gb": round(disk.total / (1024 ** 3), 2),
            "free_gb": round(disk.free / (1024 ** 3), 2),
        }
    except OSError:
        disk_info = None

    return {
        "scope": "read_only_local_diagnostics",
        "system": {
            "os": platform.system(),
            "os_release": platform.release(),
            "architecture": platform.machine(),
            "python": sys.version.split()[0],
            "logical_cpu_count": __import__("os").cpu_count(),
            "disk": disk_info,
        },
        "ollama": _ollama_status(),
        "network_scans_performed": False,
        "files_modified": False,
        "note": "Aucun scan réseau, aucune lecture de fichiers personnels et aucune modification système n'ont été effectués.",
    }
