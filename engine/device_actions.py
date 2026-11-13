from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

from memory import clear_pending_action, get_pending_action, set_pending_action

_UNLOCK_REQUEST = re.compile(
    r"\b(d[ée]verrouill(?:e|er|age)|unlock(?:\s+my)?\s+phone|ouvrir\s+mon\s+t[ée]l[ée]phone)\b",
    re.IGNORECASE,
)
_YES = {
    "oui", "oui vas-y", "vas-y", "d accord", "daccord", "je confirme",
    "confirme", "ok", "okay", "yes", "go", "fais le", "fais-le",
}
_NO = {"non", "annule", "annuler", "pas maintenant", "stop", "no"}


def _normalize(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[.!?,;:]+", "", value)
    value = re.sub(r"\s+", " ", value)
    return value


def _find_adb() -> str | None:
    located = shutil.which("adb")
    if located:
        return located
    roots = [
        os.getenv("ANDROID_HOME"),
        os.getenv("ANDROID_SDK_ROOT"),
        str(Path(os.getenv("LOCALAPPDATA", "")) / "Android" / "Sdk"),
    ]
    for root in roots:
        if not root:
            continue
        candidate = Path(root) / "platform-tools" / ("adb.exe" if os.name == "nt" else "adb")
        if candidate.is_file():
            return str(candidate)
    return None


def wake_android_screen() -> str:
    """Wake one explicitly connected Android device; never bypass its lock screen."""
    adb = _find_adb()
    if not adb:
        return (
            "Je n'ai pas pu agir : ADB est introuvable. Installe Android Platform Tools "
            "ou configure ANDROID_HOME, puis reconnecte ton téléphone."
        )
    try:
        listing = subprocess.run(
            [adb, "devices"], capture_output=True, text=True, timeout=10, check=True
        )
        devices = []
        unauthorized = False
        for line in listing.stdout.splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 2:
                if parts[1] == "device":
                    devices.append(parts[0])
                elif parts[1] == "unauthorized":
                    unauthorized = True
        if not devices:
            if unauthorized:
                return (
                    "Le téléphone est détecté, mais il n'a pas autorisé le débogage USB. "
                    "Déverrouille-le manuellement et accepte la demande RSA affichée."
                )
            return (
                "Aucun téléphone Android autorisé n'est connecté. Branche-le en USB, "
                "active le débogage USB et autorise cet ordinateur."
            )
        if len(devices) != 1:
            return (
                "Plusieurs appareils Android sont connectés. Débranche les autres pour "
                "éviter toute action sur le mauvais téléphone."
            )
        subprocess.run(
            [adb, "-s", devices[0], "shell", "input", "keyevent", "KEYCODE_WAKEUP"],
            capture_output=True, text=True, timeout=10, check=True,
        )
        return (
            "J'ai envoyé la commande de réveil à ton téléphone. Son écran doit s'allumer "
            "et afficher l'écran de verrouillage. Termine le déverrouillage avec ton PIN, "
            "ton schéma, ton mot de passe ou ta biométrie. Je ne contourne pas cette protection."
        )
    except subprocess.TimeoutExpired:
        return "La commande ADB a expiré. Vérifie la connexion USB et réessaie."
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        return f"ADB a refusé l'action. {detail[:300]}"


def handle_device_action(conversation_id: str, message: str) -> str | None:
    """Two-step, conversation-bound confirmation for waking an Android phone."""
    pending = get_pending_action(conversation_id)
    normalized = _normalize(message)

    if pending == "wake_android_screen":
        if normalized in _YES:
            clear_pending_action(conversation_id)
            return wake_android_screen()
        if normalized in _NO:
            clear_pending_action(conversation_id)
            return "D'accord, je n'ai rien fait. Le téléphone reste dans son état actuel."
        return (
            "J'attends ta confirmation pour réveiller l'écran du téléphone. "
            "Réponds « oui » pour continuer ou « non » pour annuler."
        )

    if _UNLOCK_REQUEST.search(message):
        set_pending_action(conversation_id, "wake_android_screen")
        return (
            "Je peux réveiller l'écran du téléphone Android connecté et afficher son écran "
            "de verrouillage. Je ne peux pas contourner le PIN, le schéma, le mot de passe "
            "ou la biométrie : tu devras terminer l'authentification toi-même. "
            "Veux-tu que je réveille l'écran maintenant ?"
        )
    return None
