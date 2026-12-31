import shutil
import subprocess
import sys

from config import WORKSPACE_DIR
from security import resolve_workspace_path


DIAGNOSTICS = {
    "python_version": (sys.executable, ["--version"]),
    "ollama_models": ("ollama", ["list"]),
    "git_status": ("git", ["status", "--short"]),
}


def run_diagnostic(name: str, path: str = "") -> dict:
    if name not in DIAGNOSTICS:
        raise ValueError("Diagnostic inconnu. Seules les vérifications prédéfinies sont autorisées.")
    executable, arguments = DIAGNOSTICS[name]
    working_directory = WORKSPACE_DIR
    if name == "git_status":
        target = resolve_workspace_path(path)
        if not target.exists() or not target.is_dir():
            raise ValueError("Le dossier du projet est introuvable.")
        working_directory = target
        executable, arguments = "git", ["status", "--short"]
    resolved = executable if executable == sys.executable else shutil.which(executable)
    if not resolved:
        return {
            "diagnostic": name,
            "status": "unavailable",
            "output": f"{executable} n'est pas installé ou absent du PATH."
        }
    try:
        result = subprocess.run(
            [resolved, *arguments],
            cwd=str(working_directory),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=8,
            check=False,
            shell=False
        )
    except subprocess.TimeoutExpired:
        return {"diagnostic": name, "status": "timeout", "output": "Délai maximal de 8 secondes dépassé."}
    output = (result.stdout + result.stderr).strip()
    return {
        "diagnostic": name,
        "status": "ok" if result.returncode == 0 else "error",
        "return_code": result.returncode,
        "output": output[:10000]
    }
