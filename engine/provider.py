import json
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen
from config import (
    OLLAMA_MODEL,
    OLLAMA_URL,
    OLLAMA_TIMEOUT,
    OLLAMA_KEEP_ALIVE,
    MODEL_TEMPERATURE,
    MODEL_CONTEXT_SIZE,
    MODEL_MAX_OUTPUT,
)


class ModelUnavailable(RuntimeError):
    pass


def _request_json(path: str, payload: dict | None = None, timeout: int | None = None) -> dict:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        f"{OLLAMA_URL}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="GET" if payload is None else "POST",
    )
    try:
        with urlopen(request, timeout=timeout or OLLAMA_TIMEOUT) as response:
            return json.loads(response.read().decode("utf-8"))
    except (URLError, HTTPError, TimeoutError, OSError, ValueError) as exc:
        raise ModelUnavailable(
            f"Ollama est inaccessible sur {OLLAMA_URL}. Vérifie qu'il est démarré. Détail : {exc}"
        ) from exc


def generate_reply(messages: list[dict[str, str]]) -> str:
    if not OLLAMA_MODEL:
        raise ModelUnavailable(
            "Aucun modèle n'est configuré. Définis CODEMASTER_OLLAMA_MODEL "
            "(par exemple qwen2.5:1.5b) dans le fichier .env."
        )

    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "keep_alive": OLLAMA_KEEP_ALIVE,
        "options": {
            "temperature": MODEL_TEMPERATURE,
            "num_ctx": MODEL_CONTEXT_SIZE,
            "num_predict": MODEL_MAX_OUTPUT,
        },
    }
    result = _request_json("/api/chat", payload)
    content = result.get("message", {}).get("content", "")
    if not isinstance(content, str) or not content.strip():
        raise ModelUnavailable("Le modèle a répondu, mais sa réponse était vide.")
    return content.strip()


def provider_health() -> dict[str, object]:
    if not OLLAMA_MODEL:
        return {
            "configured": False,
            "available": False,
            "model": None,
            "model_installed": False,
            "detail": "Aucun modèle configuré.",
        }
    try:
        result = _request_json("/api/tags", timeout=3)
        models = result.get("models", [])
        installed = any(
            item.get("name") == OLLAMA_MODEL
            or item.get("model") == OLLAMA_MODEL
            for item in models
        )
        return {
            "configured": True,
            "available": True,
            "model": OLLAMA_MODEL,
            "model_installed": installed,
            "detail": "Modèle trouvé." if installed else "Ollama fonctionne, mais ce modèle n'est pas installé.",
        }
    except ModelUnavailable as exc:
        return {
            "configured": True,
            "available": False,
            "model": OLLAMA_MODEL,
            "model_installed": False,
            "detail": str(exc),
        }
