import json
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen

from config import (
    CLOUD_API_KEY,
    CLOUD_BASE_URL,
    CLOUD_MODEL,
    MODEL_TIMEOUT,
    OLLAMA_MODEL,
    OLLAMA_URL,
    SYSTEM_PROMPT,
)


class ModelUnavailable(RuntimeError):
    pass


def _post_json(url: str, payload: dict, headers: dict | None = None) -> dict:
    request_headers = {"Content-Type": "application/json"}
    if headers:
        request_headers.update(headers)
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=request_headers,
        method="POST",
    )
    with urlopen(request, timeout=MODEL_TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def _with_system_message(messages: list[dict[str, str]]) -> list[dict[str, str]]:
    return [{"role": "system", "content": SYSTEM_PROMPT}, *messages]


def _generate_local(messages: list[dict[str, str]]) -> str:
    if not OLLAMA_MODEL:
        raise ModelUnavailable("Aucun modèle Ollama n'est configuré.")
    result = _post_json(
        f"{OLLAMA_URL}/api/chat",
        {"model": OLLAMA_MODEL, "messages": _with_system_message(messages), "stream": False},
    )
    reply = (result.get("message") or {}).get("content", "").strip()
    if not reply:
        raise ModelUnavailable("Ollama a renvoyé une réponse vide.")
    return reply


def _generate_cloud(messages: list[dict[str, str]]) -> str:
    if not CLOUD_BASE_URL or not CLOUD_API_KEY or not CLOUD_MODEL:
        raise ModelUnavailable(
            "Le fournisseur cloud n'est pas configuré. Renseigne CODEMASTER_CLOUD_BASE_URL, "
            "CODEMASTER_CLOUD_API_KEY et CODEMASTER_CLOUD_MODEL."
        )
    result = _post_json(
        f"{CLOUD_BASE_URL}/chat/completions",
        {"model": CLOUD_MODEL, "messages": _with_system_message(messages), "stream": False},
        {"Authorization": f"Bearer {CLOUD_API_KEY}"},
    )
    choices = result.get("choices") or []
    reply = choices[0].get("message", {}).get("content", "").strip() if choices else ""
    if not reply:
        raise ModelUnavailable("Le fournisseur cloud a renvoyé une réponse vide.")
    return reply


def generate_reply(messages: list[dict[str, str]], mode: str = "auto") -> tuple[str, str]:
    if mode == "local":
        return _generate_local(messages), "local"
    if mode == "cloud":
        return _generate_cloud(messages), "cloud"
    if mode != "auto":
        raise ModelUnavailable("Mode inconnu. Utilise auto, local ou cloud.")

    try:
        return _generate_local(messages), "local"
    except (URLError, HTTPError, TimeoutError, OSError, ValueError, KeyError, ModelUnavailable) as local_error:
        try:
            return _generate_cloud(messages), "cloud"
        except (URLError, HTTPError, TimeoutError, OSError, ValueError, KeyError, ModelUnavailable) as cloud_error:
            raise ModelUnavailable(
                f"Le modèle local est indisponible ({local_error}). "
                f"Le secours cloud n'a pas fonctionné ({cloud_error})."
            ) from cloud_error
