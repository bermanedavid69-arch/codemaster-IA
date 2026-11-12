import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from actions import preview_write
from config import OLLAMA_MODEL, OLLAMA_URL
from prompts import SYSTEM_PROMPT
from provider import ModelUnavailable
from workspace import list_workspace, read_workspace_file, search_workspace
from tasks import list_tasks
from windows_agent import prepare_action, inspect_active_window, inspect_active_window_controls, inspect_open_windows
from screen_perception import inspect_screen
from orchestration import create_plan, list_plans, resume_plan, claim_next_step
from process_manager import list_processes
from app_manager import list_installed_apps
from self_improvement import prepare_improvement
from cybersecurity import audit_local_security, hash_workspace_file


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
                        "enum": ["launch_app", "open_url", "create_folder", "copy_file", "move_file", "rename_file", "open_file", "delete_item", "close_window", "launch_installed_app", "install_winget", "run_workspace_tests", "gui_click", "gui_type_text", "gui_hotkey", "gui_click_control", "gui_set_control_text"]
                    },
                    "app": {"type": "string", "enum": ["notepad", "calculator", "explorer", "settings"]},
                    "app_id": {"type": "string"},
                    "url": {"type": "string"},
                    "path": {"type": "string"},
                    "source": {"type": "string"},
                    "destination": {"type": "string"},
                    "package_id": {"type": "string"},
                    "x": {"type": "integer"},
                    "y": {"type": "integer"},
                    "text": {"type": "string"},
                    "hotkey": {"type": "string", "enum": ["ctrl+l", "ctrl+s", "ctrl+c", "ctrl+v", "ctrl+a", "ctrl+f", "alt+tab", "esc", "enter", "tab"]},
                    "control_name": {"type": "string"},
                    "hwnd": {"type": "integer"},
                    "process_id": {"type": "integer"},
                    "title": {"type": "string"},
                    "control_type": {"type": "string", "enum": ["Button", "MenuItem", "TabItem", "CheckBox", "RadioButton", "Edit"]}
                },
                "required": ["action_type"]
            }
        }
    }    ,
    {
        "type": "function",
        "function": {
            "name": "inspect_active_window",
            "description": "Lire le titre de la fenêtre Windows active et la taille de l'écran. Lecture seule : ne clique pas et ne saisit rien.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    }    ,
    {
        "type": "function",
        "function": {
            "name": "inspect_active_window_controls",
            "description": "Lister les boutons, champs et contrôles accessibles de la fenêtre Windows active. Lecture seule, sans clic ni saisie. Nécessite pywinauto.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_installed_apps",
            "description": "Lister les applications dont un raccourci est présent dans le menu Démarrer Windows. Lecture seule.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_windows_processes",
            "description": "Lister les processus Windows et leur mémoire utilisée. Lecture seule ; ne ferme aucun processus.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "inspect_open_windows",
            "description": "Lister les fenêtres visibles et applications ouvertes sous Windows, en lecture seule.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "inspect_screen",
            "description": "Analyser l'écran Windows actuel en lecture seule. Utilise l'OCR local si installé et renvoie les textes reconnus ; n'enregistre pas la capture et ne l'envoie à aucun service distant.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "prepare_self_improvement",
            "description": "Sur demande explicite d'auto-amélioration, demander au modèle local Qwen Coder une amélioration ciblée d'un fichier autorisé, puis préparer un diff. Ne modifie aucun fichier ; l'application sur une branche Git isolée et les tests attendent une approbation séparée.",
            "parameters": {
                "type": "object",
                "properties": {
                    "goal": {"type": "string"},
                    "path": {"type": "string", "description": "Chemin relatif exact du fichier autorisé, par exemple engine/agent.py ou engine/prompts.py."}
                },
                "required": ["goal", "path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "audit_local_cybersecurity",
            "description": "Effectuer un audit défensif en lecture seule de ce PC Windows : état du pare-feu, état Microsoft Defender et ports locaux en écoute. Ne scanne aucun réseau distant et ne modifie rien.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "hash_workspace_file",
            "description": "Calculer l'empreinte SHA-256 d'un fichier existant dans le workspace autorisé, sans le modifier. Les chemins hors workspace et les fichiers contenant des secrets sont refusés.",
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
            "name": "create_orchestration_plan",
            "description": "Pour une mission qui demande plusieurs actions ou plusieurs étapes, créer un plan persistant de 1 à 50 étapes concrètes. Créer le plan ne lance aucune action.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "goal": {"type": "string"},
                    "steps": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 50}
                },
                "required": ["title", "goal", "steps"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_orchestration_plans",
            "description": "Lister les plans persistants et leur progression.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "resume_orchestration_plan",
            "description": "Reprendre explicitement un plan suspendu après confirmation de l'utilisateur. Ne déclenche pas automatiquement une action Windows.",
            "parameters": {
                "type": "object",
                "properties": {"plan_id": {"type": "string"}},
                "required": ["plan_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_next_orchestration_step",
            "description": "Obtenir une seule étape du plan déjà repris. Toute action réelle reste séparément soumise à approbation.",
            "parameters": {
                "type": "object",
                "properties": {"plan_id": {"type": "string"}},
                "required": ["plan_id"]
            }
        }
    }
]


def _dispatch(name: str, arguments: dict) -> dict:
    if not isinstance(arguments, dict):
        raise ValueError("Les arguments de l'outil doivent être un objet.")
    if name == "inspect_active_window":
        return inspect_active_window()
    if name == "inspect_active_window_controls":
        return inspect_active_window_controls()
    if name == "list_installed_apps":
        return list_installed_apps()
    if name == "list_windows_processes":
        return list_processes()
    if name == "inspect_open_windows":
        return inspect_open_windows()
    if name == "inspect_screen":
        result = inspect_screen(include_image=False)
        return {key: value for key, value in result.items() if key != "image_base64"}
    if name == "prepare_self_improvement":
        return prepare_improvement(
            str(arguments.get("goal", "")),
            str(arguments.get("path", ""))
        )
    if name == "audit_local_cybersecurity":
        return audit_local_security()
    if name == "hash_workspace_file":
        return hash_workspace_file(str(arguments.get("path", "")))
    if name == "create_orchestration_plan":
        return create_plan(
            str(arguments.get("title", "")),
            str(arguments.get("goal", "")),
            arguments.get("steps", [])
        )
    if name == "list_orchestration_plans":
        return {"plans": list_plans()}
    if name == "resume_orchestration_plan":
        return resume_plan(str(arguments.get("plan_id", "")))
    if name == "get_next_orchestration_step":
        return claim_next_step(str(arguments.get("plan_id", "")))
    if name == "propose_windows_action":
        action_type = str(arguments.get("action_type", ""))
        allowed_keys = {"app", "url", "path", "source", "destination", "package_id", "x", "y", "text", "hotkey", "control_name", "control_type", "hwnd", "process_id", "title", "app_id"}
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
                elif name == "prepare_self_improvement":
                    pending_actions.append({
                        "action_type": "self_improvement",
                        "proposal_id": output["proposal_id"],
                        "path": output["path"],
                        "summary": output["summary"],
                        "diff": output["diff"],
                        "confirmation_token": output["confirmation_token"],
                        "expires_at": output["expires_at"],
                        "requires_confirmation": True
                    })
                    safe_output = {
                        key: value for key, value in output.items()
                        if key != "confirmation_token"
                    }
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
            if name in {"propose_windows_action", "preview_file_write", "prepare_self_improvement"} and pending_actions:
                return (
                    "J'ai préparé une seule action. Elle attend ton approbation explicite avant que je poursuive le plan.",
                    pending_actions
                )

    return (
        "J'ai atteint la limite d'étapes automatiques pour cette demande. "
        "Voici ce que j'ai pu analyser ; vérifie les propositions avant toute modification.",
        pending_actions
    )
