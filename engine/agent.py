import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from actions import preview_write
from config import OLLAMA_MODEL, OLLAMA_URL
from diagnostics import run_diagnostic
from prompts import SYSTEM_PROMPT
from provider import ModelUnavailable
from workspace import list_workspace, read_workspace_file, search_workspace
from tasks import create_task, list_tasks
from windows_agent import prepare_action


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_workspace",
            "description": "Lister les fichiers et dossiers du projet dans le workspace autorisé.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Chemin relatif, vide pour la racine."}},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_workspace_file",
            "description": "Lire un fichier texte du workspace autorisé.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_workspace",
            "description": "Rechercher un texte dans les fichiers du workspace autorisé.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "path": {"type": "string"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "preview_file_write",
            "description": "Préparer la création ou modification d'un fichier texte. Ne modifie jamais le fichier : renvoie un diff qui nécessitera une confirmation distincte.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"}
                },
                "required": ["path", "content"]
            }
        }
    }
    ,
    {
        "type": "function",
        "function": {
            "name": "run_diagnostic",
            "description": "Lancer une vérification système prédéfinie, sans commande libre ni modification du système.",
            "parameters": {
                "type": "object",
                "properties": {
                    "diagnostic": {
                        "type": "string",
                        "enum": ["python_version", "ollama_models", "git_status"]
                    },
                    "path": {"type": "string", "description": "Pour git_status uniquement : dossier relatif dans le workspace."}
                },
                "required": ["diagnostic"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_task_plan",
            "description": "Créer un plan de travail persistant avec des étapes que l'utilisateur pourra suivre. Ne lance aucune action système.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "goal": {"type": "string"},
                    "steps": {"type": "array", "items": {"type": "string"}}
                },
                "required": ["title", "goal", "steps"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_task_plans",
            "description": "Lister les plans de tâches enregistrés et leur progression.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    }    ,
    {
        "type": "function",
        "function": {
            "name": "propose_windows_action",
            "description": "Préparer une action Windows sans l'exécuter. L'utilisateur doit ensuite approuver explicitement cette action dans l'interface. Ne jamais prétendre qu'elle est faite avant le résultat d'approbation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action_type": {
                        "type": "string",
                        "enum": ["launch_app", "open_url", "create_folder", "copy_file", "install_winget", "run_workspace_tests"]
                    },
                    "app": {"type": "string", "enum": ["notepad", "calculator", "explorer", "settings"]},
                    "url": {"type": "string"},
                    "path": {"type": "string"},
                    "source": {"type": "string"},
                    "destination": {"type": "string"},
                    "package_id": {"type": "string"}
                },
                "required": ["action_type"]
            }
        }
    }
]


def _dispatch(name: str, arguments: dict) -> dict:
    if not isinstance(arguments, dict):
        raise ValueError("Les arguments de l'outil doivent être un objet.")
    if name == "propose_windows_action":
        action_type = str(arguments.get("action_type", ""))
        allowed_keys = {"app", "url", "path", "source", "destination", "package_id"}
        action_args = {key: value for key, value in arguments.items() if key in allowed_keys}
        return prepare_action(action_type, action_args)
    if name == "list_workspace":
        result = list_workspace(str(arguments.get("path", "")))
        result["entries"] = result["entries"][:80]
        return result
    if name == "read_workspace_file":
        result = read_workspace_file(str(arguments.get("path", "")))
        content = result["content"]
        result["content"] = content[:12000]
        result["truncated"] = len(content) > 12000
        return result
    if name == "search_workspace":
        result = search_workspace(
            str(arguments.get("query", "")),
            str(arguments.get("path", ""))
        )
        result["matches"] = result["matches"][:30]
        return result
    if name == "run_diagnostic":
        return run_diagnostic(str(arguments.get("diagnostic", "")), str(arguments.get("path", "")))
    if name == "create_task_plan":
        return create_task(
            str(arguments.get("title", "")),
            str(arguments.get("goal", "")),
            arguments.get("steps", [])
        )
    if name == "list_task_plans":
        return {"tasks": list_tasks()}
    if name == "preview_file_write":
        result = preview_write(
            str(arguments.get("path", "")),
            str(arguments.get("content", ""))
        )
        return result
    raise ValueError("Outil inconnu ou non autorisé.")


def run_agent(messages: list[dict[str, str]]) -> tuple[str, list[dict]]:
    if not OLLAMA_MODEL:
        raise ModelUnavailable("Aucun modèle local n'est configuré.")

    conversation = [{"role": "system", "content": SYSTEM_PROMPT}]
    conversation.extend(messages[-20:])
    pending_actions = []

    for _ in range(3):
        payload = {
            "model": OLLAMA_MODEL,
            "messages": conversation,
            "tools": TOOLS,
            "stream": False,
            "options": {"num_ctx": 2048, "temperature": 0.2}
        }
        request = Request(
            f"{OLLAMA_URL}/api/chat",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        try:
            with urlopen(request, timeout=90) as response:
                result = json.loads(response.read().decode("utf-8"))
        except (URLError, HTTPError, TimeoutError, ValueError) as exc:
            raise ModelUnavailable(f"Échec de la requête Ollama : {exc}") from exc

        message = result.get("message") or {}
        tool_calls = message.get("tool_calls") or []
        if not tool_calls:
            reply = str(message.get("content", "")).strip()
            if not reply:
                raise ModelUnavailable("Le modèle a renvoyé une réponse vide.")
            return reply, pending_actions

        conversation.append(message)
        for call in tool_calls[:4]:
            function = call.get("function") or {}
            name = str(function.get("name", ""))
            arguments = function.get("arguments") or {}
            try:
                output = _dispatch(name, arguments)
                if name == "propose_windows_action":
                    pending_actions.append({
                        "plan_id": output["plan_id"],
                        "action_type": output["action_type"],
                        "description": output["description"],
                        "risk": output["risk"],
                        "confirmation_token": output["confirmation_token"],
                        "expires_at": output["expires_at"],
                        "requires_confirmation": True
                    })
                    safe_output = {key: value for key, value in output.items() if key != "confirmation_token"}
                elif name == "preview_file_write":
                    pending_actions.append({
                        "action_id": output["action_id"],
                        "path": output["path"],
                        "operation": output["operation"],
                        "diff": output["diff"],
                        "confirmation_token": output["confirmation_token"],
                        "expires_at": output["expires_at"],
                        "requires_confirmation": True
                    })
                    safe_output = {
                        key: value for key, value in output.items()
                        if key != "confirmation_token"
                    }
                else:
                    safe_output = output
            except Exception as exc:
                safe_output = {"error": str(exc)}
            conversation.append({
                "role": "tool",
                "tool_name": name,
                "content": json.dumps(safe_output, ensure_ascii=False, default=str)[:16000]
            })

    return (
        "J'ai atteint la limite d'étapes automatiques pour cette demande. "
        "Voici ce que j'ai pu analyser ; vérifie les propositions avant toute modification.",
        pending_actions
    )
