import json
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen
from config import OLLAMA_MODEL, OLLAMA_URL


class ModelUnavailable(RuntimeError):
    pass


def generate_reply(messages: list[dict[str, str]]) -> str:
    if not OLLAMA_MODEL:
        raise ModelUnavailable("Aucun modèle local n'est configuré. Configure CODEMASTER_OLLAMA_MODEL après avoir installé Ollama et téléchargé un modèle.")

    payload = {"model": OLLAMA_MODEL, "messages": messages, "stream": False}
    request = Request(
        f"{OLLAMA_URL}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))
        return result["message"]["content"]
    except (URLError, HTTPError, TimeoutError, KeyError, ValueError) as exc:
        raise ModelUnavailable(f"Le modèle local n'est pas disponible : {exc}") from exc
