from uuid import uuid4
import secrets
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field

from config import HOST, PORT, API_KEY
from memory import initialize, save_message, get_history
from provider import ModelUnavailable
from agent import run_agent
from permissions import describe_policy
from audit import log_event, recent_events
from workspace import list_workspace, read_workspace_file, search_workspace
from actions import initialize_actions, preview_write, apply_write, rollback_write, list_pending_writes
from tasks import initialize_tasks, create_task, list_tasks, get_task, update_step
from command_runner import initialize_commands, preview_command, execute_approved
from windows_agent import (
    initialize_windows_agent, list_pending_actions, approve_action, reject_action,
    inspect_active_window, inspect_active_window_controls, inspect_open_windows
)
from process_manager import list_processes
from app_manager import list_installed_apps
from orchestration import (
    initialize_orchestration, create_plan, get_plan, list_plans, resume_plan,
    recover_interrupted_plans, complete_linked_action
)
from mission_runner import prepare_next_step

app = FastAPI(
    title="CodeMaster AI Engine",
    description="Moteur local-first avec agent Windows supervisé et missions persistantes.",
    version="0.8.0-agent-foundation",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    mode: str
    pending_actions: list[dict] = Field(default_factory=list)


class FilePreviewRequest(BaseModel):
    path: str = Field(min_length=1, max_length=500)
    content: str = Field(max_length=200000)


class ConfirmationRequest(BaseModel):
    confirmation_token: str = Field(min_length=20, max_length=200)


class RejectActionRequest(BaseModel):
    plan_id: str = Field(min_length=1, max_length=100)


class RollbackRequest(BaseModel):
    action_id: str = Field(min_length=1, max_length=100)


class CommandPreviewRequest(BaseModel):
    command: str
    package_name: str = Field(default="", max_length=100)


class MissionRequest(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    goal: str = Field(min_length=1, max_length=3000)
    steps: list[str] = Field(min_length=1, max_length=50)


class TaskRequest(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    goal: str = Field(min_length=1, max_length=3000)
    steps: list[str] = Field(min_length=1, max_length=30)


def require_agent_auth(authorization: str | None) -> None:
    if not API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Les actions distantes sont désactivées : configure CODEMASTER_API_KEY avant d'activer l'agent."
        )
    supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
    if not secrets.compare_digest(supplied, API_KEY):
        raise HTTPException(status_code=401, detail="Authentification de l'agent invalide.")


def _http_error(exc: Exception) -> HTTPException:
    return HTTPException(status_code=400, detail=str(exc))


@app.on_event("startup")
def startup() -> None:
    initialize()
    initialize_actions()
    initialize_tasks()
    initialize_commands()
    initialize_windows_agent()
    initialize_orchestration()
    recover_interrupted_plans()


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "application": "CodeMaster AI",
        "version": app.version,
        "agent_enabled": bool(API_KEY)
    }


@app.get("/security/policy")
def security_policy(authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    return describe_policy()


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, authorization: str | None = Header(default=None)) -> ChatResponse:
    if API_KEY:
        supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
        if not secrets.compare_digest(supplied, API_KEY):
            raise HTTPException(status_code=401, detail="Authentification API invalide.")
    conversation_id = request.conversation_id or str(uuid4())
    history = get_history(conversation_id)
    save_message(conversation_id, "user", request.message)
    history.append({"role": "user", "content": request.message})
    try:
        reply, pending_actions = run_agent(history)
        mode = "local"
    except ModelUnavailable as exc:
        reply = f"Le modèle local n'est pas disponible : {exc}"
        pending_actions = []
        mode = "setup"
    save_message(conversation_id, "assistant", reply)
    return ChatResponse(
        conversation_id=conversation_id,
        reply=reply,
        mode=mode,
        pending_actions=pending_actions
    )


@app.get("/workspace")
def workspace_files(path: str = "", authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        result = list_workspace(path)
        log_event("workspace.list", {"path": path, "count": len(result["entries"])})
        return result
    except Exception as exc:
        raise _http_error(exc) from exc


@app.get("/workspace/read")
def workspace_read(path: str, authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        result = read_workspace_file(path)
        log_event("workspace.read", {"path": path, "bytes": result["bytes"]})
        return result
    except Exception as exc:
        raise _http_error(exc) from exc


@app.get("/workspace/search")
def workspace_search(query: str, path: str = "", authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        return search_workspace(query, path)
    except Exception as exc:
        raise _http_error(exc) from exc


@app.post("/files/preview")
def file_preview(request: FilePreviewRequest, authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        result = preview_write(request.path, request.content)
        log_event("file.preview", {"path": request.path, "action_id": result.get("action_id")})
        return result
    except Exception as exc:
        raise _http_error(exc) from exc


@app.post("/files/apply")
def file_apply(request: ConfirmationRequest, authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        result = apply_write(request.confirmation_token)
        log_event("file.apply", {"action_id": result.get("action_id"), "status": result.get("status")})
        return result
    except Exception as exc:
        raise _http_error(exc) from exc


@app.post("/files/rollback")
def file_rollback(request: RollbackRequest, authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        return rollback_write(request.action_id)
    except Exception as exc:
        raise _http_error(exc) from exc


@app.get("/files/pending")
def files_pending(authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    return {"pending": list_pending_writes()}


@app.get("/windows/pending")
def windows_pending(authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    return {"pending": list_pending_actions()}


@app.post("/windows/approve")
def windows_approve(request: ConfirmationRequest, authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        result = approve_action(request.confirmation_token)
        complete_linked_action(result["plan_id"], result["status"], str(result.get("result", "")))
        log_event("windows.action", {"plan_id": result["plan_id"], "status": result["status"]})
        return result
    except Exception as exc:
        raise _http_error(exc) from exc


@app.post("/windows/reject")
def windows_reject(request: RejectActionRequest, authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        result = reject_action(request.plan_id)
        complete_linked_action(request.plan_id, "rejected", "Action refusée par l'utilisateur.")
        log_event("windows.action.rejected", {"plan_id": request.plan_id})
        return result
    except Exception as exc:
        raise _http_error(exc) from exc


@app.get("/windows/active-window")
def windows_active_window(authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        return inspect_active_window()
    except Exception as exc:
        raise _http_error(exc) from exc


@app.get("/windows/active-window/controls")
def windows_active_window_controls(authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        return inspect_active_window_controls()
    except Exception as exc:
        raise _http_error(exc) from exc


@app.get("/windows/open-windows")
def windows_open_windows(authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        return inspect_open_windows()
    except Exception as exc:
        raise _http_error(exc) from exc


@app.get("/windows/processes")
def windows_processes(authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        return list_processes()
    except Exception as exc:
        raise _http_error(exc) from exc


@app.get("/windows/applications")
def windows_applications(authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        return list_installed_apps()
    except Exception as exc:
        raise _http_error(exc) from exc


@app.post("/commands/preview")
def command_preview(request: CommandPreviewRequest, authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        return preview_command(request.command, request.package_name)
    except Exception as exc:
        raise _http_error(exc) from exc


@app.post("/commands/execute")
def command_execute(request: ConfirmationRequest, authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        return execute_approved(request.confirmation_token)
    except Exception as exc:
        raise _http_error(exc) from exc


@app.get("/audit/recent")
def audit_recent(limit: int = 50, authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    return {"events": recent_events(limit)}


@app.post("/missions")
def mission_create(request: MissionRequest, authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        plan = create_plan(request.title, request.goal, request.steps)
        log_event("mission.created", {"plan_id": plan["id"], "steps": len(request.steps)})
        return {"plan": plan}
    except Exception as exc:
        raise _http_error(exc) from exc


@app.get("/missions")
def missions_list(authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    return {"plans": list_plans()}


@app.get("/missions/{plan_id}")
def mission_get(plan_id: str, authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        return {"plan": get_plan(plan_id)}
    except Exception as exc:
        raise _http_error(exc) from exc


@app.post("/missions/{plan_id}/resume")
def mission_resume(plan_id: str, authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        return {"plan": resume_plan(plan_id)}
    except Exception as exc:
        raise _http_error(exc) from exc


@app.post("/missions/{plan_id}/next")
def mission_next(plan_id: str, authorization: str | None = Header(default=None)) -> dict:
    require_agent_auth(authorization)
    try:
        return prepare_next_step(plan_id)
    except Exception as exc:
        raise _http_error(exc) from exc


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=HOST, port=PORT, reload=False)
