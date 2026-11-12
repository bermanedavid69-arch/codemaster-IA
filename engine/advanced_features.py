from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from audit import log_event
from diagnostics import run_diagnostic
from provider import ModelUnavailable
from orchestration import (
    create_plan, list_plans, get_plan, resume_plan, claim_next_step,
    update_step, recover_interrupted_plans, complete_linked_action, get_action_link
)
from screen_perception import inspect_screen
from process_manager import list_processes
from app_manager import list_installed_apps
from self_improvement import prepare_improvement, approve_improvement, list_pending_improvements, ImprovementError
from mission_runner import prepare_next_step
from cybersecurity import audit_local_security, hash_workspace_file

router = APIRouter()


class CybersecurityHashRequest(BaseModel):
    path: str = Field(min_length=1, max_length=500)


class ScreenRequest(BaseModel):
    include_image: bool = True


class PlanRequest(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    goal: str = Field(min_length=1, max_length=3000)
    steps: list[str] = Field(min_length=1, max_length=50)


class StepUpdateRequest(BaseModel):
    status: str
    result: str = Field(default="", max_length=4000)


class ImprovementRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=2000)


class ImprovementProposalRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=2000)
    path: str = Field(min_length=1, max_length=500)


class ImprovementApprovalRequest(BaseModel):
    confirmation_token: str = Field(min_length=20, max_length=200)


@router.get("/cybersecurity/audit")
def cybersecurity_audit():
    try:
        result = audit_local_security()
        log_event("cybersecurity.local_audit", {
            "status": result.get("status"),
            "listener_count": result.get("checks", {}).get("listening_endpoints", {}).get("count", 0)
        })
        return result
    except (RuntimeError, OSError) as exc:
        log_event("cybersecurity.local_audit", {"reason": str(exc)}, "error")
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/cybersecurity/hash")
def cybersecurity_hash(request: CybersecurityHashRequest):
    try:
        result = hash_workspace_file(request.path)
        log_event("cybersecurity.file_hash", {"path": request.path, "algorithm": "SHA-256"})
        return result
    except (ValueError, OSError) as exc:
        log_event("cybersecurity.file_hash", {"path": request.path, "reason": str(exc)}, "denied")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.on_event("startup")
def _startup():
    recover_interrupted_plans()


@router.post("/screen/inspect")
def screen_inspect(request: ScreenRequest):
    try:
        result = inspect_screen(request.include_image)
        log_event("screen.inspect", {
            "ocr_status": result["ocr_status"],
            "image_included": request.include_image,
            "stored_on_disk": False
        })
        return result
    except (RuntimeError, OSError) as exc:
        log_event("screen.inspect", {"reason": str(exc)}, "error")
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/system/apps")
def system_apps():
    try:
        result = list_installed_apps()
        log_event("system.apps.inspect", {"count": len(result["applications"])})
        return result
    except (RuntimeError, OSError) as exc:
        log_event("system.apps.inspect", {"reason": str(exc)}, "error")
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/system/processes")
def system_processes():
    try:
        result = list_processes()
        log_event("system.processes.inspect", {"count": result["count_returned"]})
        return result
    except (RuntimeError, OSError) as exc:
        log_event("system.processes.inspect", {"reason": str(exc)}, "error")
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/orchestration/plans")
def orchestration_list():
    return {"plans": list_plans()}


@router.post("/orchestration/plans")
def orchestration_create(request: PlanRequest):
    try:
        plan = create_plan(request.title, request.goal, request.steps)
        log_event("orchestration.create", {"plan_id": plan["id"], "steps": len(plan["steps"])})
        return plan
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/orchestration/plans/{plan_id}")
def orchestration_detail(plan_id: str):
    try:
        return get_plan(plan_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/orchestration/plans/{plan_id}/resume")
def orchestration_resume(plan_id: str):
    try:
        plan = resume_plan(plan_id)
        log_event("orchestration.resume", {"plan_id": plan_id, "status": plan["status"]})
        return plan
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/orchestration/plans/{plan_id}/prepare")
def orchestration_prepare_step(plan_id: str):
    try:
        result = prepare_next_step(plan_id)
        log_event("orchestration.prepare_step", {
            "plan_id": plan_id,
            "step_order": result.get("step_order"),
            "status": result.get("status")
        })
        return result
    except (KeyError, ValueError, ModelUnavailable) as exc:
        log_event("orchestration.prepare_step", {"plan_id": plan_id, "reason": str(exc)}, "error")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/orchestration/plans/{plan_id}/next")
def orchestration_next(plan_id: str):
    try:
        step = claim_next_step(plan_id)
        log_event("orchestration.next", {"plan_id": plan_id, "step_order": step.get("step_order")})
        return step
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/orchestration/plans/{plan_id}/steps/{step_order}")
def orchestration_update(plan_id: str, step_order: int, request: StepUpdateRequest):
    try:
        plan = update_step(plan_id, step_order, request.status, request.result)
        log_event("orchestration.step", {
            "plan_id": plan_id, "step_order": step_order, "status": request.status
        })
        return plan
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/self-improvement/pending")
def self_improvement_pending():
    proposals = []
    for item in list_pending_improvements():
        link = get_action_link(item["proposal_id"])
        if link:
            item["orchestration_plan_id"] = link["plan_id"]
            item["orchestration_step_order"] = link["step_order"]
        proposals.append(item)
    return {"proposals": proposals}


@router.post("/self-improvement/propose")
def self_improvement_propose(request: ImprovementProposalRequest):
    try:
        result = prepare_improvement(request.goal, request.path)
        log_event("self_improvement.propose", {
            "proposal_id": result["proposal_id"],
            "path": result["path"],
            "model": result["model"]
        })
        return result
    except ImprovementError as exc:
        log_event("self_improvement.propose", {"path": request.path, "reason": str(exc)}, "denied")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/self-improvement/approve")
def self_improvement_approve(request: ImprovementApprovalRequest):
    try:
        result = approve_improvement(request.confirmation_token)
        complete_linked_action(result["proposal_id"], "success", result.get("message", "Auto-amélioration appliquée et testée."))
        log_event("self_improvement.approve", {
            "proposal_id": result["proposal_id"],
            "branch": result["branch"],
            "tests": result["tests"]
        })
        return result
    except ImprovementError as exc:
        log_event("self_improvement.approve", {"reason": str(exc)}, "denied")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/self-improvement/diagnose")
def self_improvement_diagnose():
    checks = [
        run_diagnostic("python_version"),
        run_diagnostic("ollama_models"),
        run_diagnostic("git_status")
    ]
    result = {
        "status": "completed",
        "checks": checks,
        "next_step": (
            "Analyser les fichiers concernés, proposer un diff isolé, puis exécuter "
            "les tests après confirmation. Aucun fichier n'a été modifié."
        ),
        "changes_applied": False
    }
    log_event("self_improvement.diagnose", {
        "checks": len(checks),
        "errors": sum(1 for item in checks if item["status"] != "ok")
    })
    return result


@router.post("/self-improvement/start")
def self_improvement_start(request: ImprovementRequest):
    goal = request.goal.strip()
    plan = create_plan(
        "Auto-amélioration CodeMaster AI",
        goal,
        [
            "Effectuer le diagnostic local et relever les erreurs observables.",
            "Identifier les fichiers concernés et lire leur contenu sans les modifier.",
            "Formuler une amélioration mesurable et préparer un diff isolé.",
            "Présenter les changements et attendre l'approbation avant application.",
            "Exécuter les tests autorisés, analyser les résultats et proposer une restauration si nécessaire."
        ]
    )
    log_event("self_improvement.start", {"plan_id": plan["id"], "goal": goal[:300]})
    return {
        "plan": plan,
        "mode": "supervised",
        "automatic_code_changes": False,
        "message": "Le plan est enregistré. Reprends-le explicitement pour avancer ; chaque modification et exécution de test reste soumise à approbation."
    }
