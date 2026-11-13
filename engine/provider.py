import json
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen
from config import OLLAMA_MODEL, OLLAMA_URL
from prompts import SYSTEM_PROMPT


class ModelUnavailable(RuntimeError):
    pass


def model_status() -> dict:
    if not OLLAMA_MODEL:
        return {
            "configured": False,
            "connected": False,
            "provider": "ollama",
            "model": None,
            "message": "Aucun modèle n'est configuré. Définis CODEMASTER_OLLAMA_MODEL."
        }
    request = Request(f"{OLLAMA_URL}/api/tags", method="GET")
    try:
        with urlopen(request, timeout=4) as response:
            data = json.loads(response.read().decode("utf-8"))
        installed = [item.get("name", "") for item in data.get("models", [])]
        installed_lower = {name.lower() for name in installed}
        wanted = OLLAMA_MODEL.lower()
        exact_or_tagged = wanted in installed_lower or (":" not in wanted and f"{wanted}:latest" in installed_lower)
        return {
            "configured": True,
            "connected": True,
            "provider": "ollama",
            "model": OLLAMA_MODEL,
            "installed": installed,
            "model_installed": exact_or_tagged,
            "message": "Modèle disponible." if exact_or_tagged else "Ollama répond, mais le modèle configuré n'apparaît pas dans la liste installée."
        }
    except (URLError, HTTPError, TimeoutError, ValueError) as exc:
        return {
            "configured": True,
            "connected": False,
            "provider": "ollama",
            "model": OLLAMA_MODEL,
            "message": f"Ollama est indisponible : {exc}"
        }


def generate_reply(messages: list[dict[str, str]]) -> str:
    if not OLLAMA_MODEL:
        raise ModelUnavailable("Aucun modèle local n'est configuré. Configure CODEMASTER_OLLAMA_MODEL.")

    conversation = [{"role": "system", "content": SYSTEM_PROMPT}]
    conversation.extend(messages[-20:])
    payload = {
        "model": OLLAMA_MODEL,
        "messages": conversation,
        "stream": False,
        "options": {"num_ctx": 2048, "temperature": 0.6}
    }
    request = Request(
        f"{OLLAMA_URL}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=90) as response:
            result = json.loads(response.read().decode("utf-8"))
        content = result.get("message", {}).get("content", "").strip()
        if not content:
            raise ValueError("Le modèle a renvoyé une réponse vide.")
        return content
    except (URLError, HTTPError, TimeoutError, KeyError, ValueError, AttributeError) as exc:
        raise ModelUnavailable(f"Le modèle local n'est pas disponible : {exc}") from exc
