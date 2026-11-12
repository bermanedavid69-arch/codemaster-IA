"""Read-only cybersecurity checks for the local Windows workstation.

No network probing, exploitation, credential access, process termination, or
configuration changes are performed by this module.
"""
import hashlib
import platform
import subprocess
from pathlib import Path

from security import resolve_workspace_path


MAX_HASH_BYTES = 50 * 1024 * 1024
MAX_LISTENERS = 100


def _run_read_only(command: list[str], timeout: int = 8) -> dict:
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
            shell=False,
        )
        return {
            "available": result.returncode == 0,
            "returncode": result.returncode,
            "output": (result.stdout or result.stderr or "").strip()[:12000],
        }
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": False, "error": str(exc), "output": ""}


def audit_local_security() -> dict:
    """Collect a small, read-only security snapshot of this Windows PC."""
    if platform.system() != "Windows":
        return {
            "status": "unsupported",
            "message": "Cet audit local est actuellement prévu pour Windows.",
            "checks": {},
        }

    netstat = _run_read_only(["netstat", "-ano"])
    listeners = []
    if netstat["available"]:
        for line in netstat["output"].splitlines():
            parts = line.split()
            if len(parts) >= 4 and parts[0].upper() in {"TCP", "UDP"}:
                state = parts[-2].upper() if parts[0].upper() == "TCP" and len(parts) >= 5 else ""
                if parts[0].upper() == "UDP" or state == "LISTENING":
                    listeners.append({
                        "protocol": parts[0].upper(),
                        "local_endpoint": parts[1],
                        "state": state or "BOUND",
                        "pid": parts[-1],
                    })
                    if len(listeners) >= MAX_LISTENERS:
                        break

    firewall = _run_read_only(["netsh", "advfirewall", "show", "allprofiles"])
    defender = _run_read_only([
        "powershell", "-NoProfile", "-NonInteractive", "-Command",
        "Get-MpComputerStatus | Select-Object AntivirusEnabled,RealTimeProtectionEnabled,AntispywareEnabled | ConvertTo-Json -Compress",
    ], timeout=12)

    warnings = []
    if not firewall["available"]:
        warnings.append("État du pare-feu Windows non vérifié.")
    elif "OFF" in firewall["output"].upper():
        warnings.append("Le résultat du pare-feu contient un profil désactivé ; vérification humaine recommandée.")
    if not defender["available"]:
        warnings.append("État de Microsoft Defender indisponible ou non pris en charge.")
    if not netstat["available"]:
        warnings.append("Impossible de lire les ports locaux en écoute.")

    return {
        "status": "completed",
        "scope": "ordinateur Windows local uniquement",
        "read_only": True,
        "checks": {
            "listening_endpoints": {
                "available": netstat["available"],
                "count": len(listeners),
                "items": listeners,
                "truncated": len(listeners) >= MAX_LISTENERS,
            },
            "windows_firewall": firewall,
            "microsoft_defender": defender,
        },
        "warnings": warnings,
        "limitations": [
            "Un port en écoute n'est pas automatiquement une vulnérabilité.",
            "Cet audit ne scanne aucun autre appareil et ne teste aucune exploitation.",
            "Les résultats dépendent des outils et droits disponibles sur Windows.",
        ],
    }


def hash_workspace_file(relative_path: str) -> dict:
    """Calculate SHA-256 for one regular file inside the approved workspace."""
    target = resolve_workspace_path(relative_path)
    if not target.exists() or not target.is_file():
        raise ValueError("Le chemin doit désigner un fichier existant du workspace.")
    if target.stat().st_size > MAX_HASH_BYTES:
        raise ValueError("Fichier trop volumineux pour l'analyse (limite : 50 Mo).")

    digest = hashlib.sha256()
    with target.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)

    return {
        "path": relative_path,
        "algorithm": "SHA-256",
        "sha256": digest.hexdigest(),
        "size_bytes": target.stat().st_size,
        "read_only": True,
    }
