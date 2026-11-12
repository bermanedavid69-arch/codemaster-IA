from agent import run_agent
from orchestration import (
    get_plan, claim_next_step, update_step, link_action_to_step
)
from provider import ModelUnavailable


def prepare_next_step(plan_id):
    plan = get_plan(plan_id)
    if plan["status"] != "running":
        raise ValueError("Reprends explicitement le plan avant de préparer une étape.")
    step = claim_next_step(plan_id)
    if step.get("status") == "completed":
        return step

    completed = [
        f"- Étape {item['step_order']} : {item['description']}\n  Résultat : {item['result']}"
        for item in plan["steps"] if item["status"] == "completed"
    ]
    history = "\n".join(completed[-10:]) or "Aucune étape précédente."
    instruction = (
        "Tu exécutes une mission persistante CodeMaster AI.\n"
        f"Objectif général : {plan['goal']}\n"
        f"Étape actuelle ({step['step_order']}/{len(plan['steps'])}) : {step['description']}\n"
        f"Étapes déjà terminées :\n{history}\n\n"
        "Réalise uniquement l'étape actuelle. Utilise les outils de lecture nécessaires. "
        "Si une action modifie Windows, ouvre une application, clique, saisit du texte, "
        "installe, déplace ou supprime un fichier, prépare une seule proposition et attends "
        "l'approbation. N'enchaîne jamais une deuxième action réelle dans cette réponse. "
        "Ne déclare pas l'étape terminée si l'action attend encore une approbation. "
        "Si la cible est ambiguë, pose une question au lieu d'inventer."
    )
    try:
        reply, pending_actions = run_agent([{"role": "user", "content": instruction}])
    except ModelUnavailable as exc:
        update_step(plan_id, step["step_order"], "blocked", str(exc))
        raise

    if pending_actions:
        linked = []
        for action in pending_actions:
            action_id = (
                action.get("plan_id")
                or action.get("action_id")
                or action.get("proposal_id")
            )
            if action_id:
                link_action_to_step(action_id, plan_id, step["step_order"])
            action["orchestration_plan_id"] = plan_id
            action["orchestration_step_order"] = step["step_order"]
            linked.append(action)
        return {
            "status": "awaiting_approval",
            "plan_id": plan_id,
            "step_order": step["step_order"],
            "reply": reply,
            "pending_actions": linked,
            "message": "L'étape attend l'approbation de l'action proposée."
        }

    if reply.startswith("J'ai atteint la limite d'étapes automatiques"):
        update_step(plan_id, step["step_order"], "blocked", reply)
        return {
            "status": "blocked",
            "plan_id": plan_id,
            "step_order": step["step_order"],
            "reply": reply,
            "pending_actions": []
        }

    updated = update_step(plan_id, step["step_order"], "completed", reply)
    return {
        "status": "step_completed",
        "plan": updated,
        "reply": reply,
        "pending_actions": []
    }
