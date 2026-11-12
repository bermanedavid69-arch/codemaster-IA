from uuid import uuid4
import sqlite3
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from config import HOST, PORT
from memory import (
    initialize, save_message, get_history, create_project, list_projects,
    add_memory, list_memories, delete_memory, relevant_memories, update_memory, search_memories
)
from provider import model_status, ModelUnavailable
from agent import run_agent
from workspace import list_workspace, read_workspace_file, search_workspace
from security import WorkspaceAccessError, resolve_workspace_path
from permissions import describe_policy
from audit import log_event, recent_events
from actions import ActionError, initialize_actions, preview_write, apply_write, rollback_write, list_pending_writes
from tasks import initialize_tasks, create_task, list_tasks, get_task, update_step
from command_runner import initialize_commands, preview_command, execute_approved
from windows_agent import (
    initialize_windows_agent, list_pending_actions, approve_action, reject_action
)
from advanced_features import router as advanced_router
from orchestration import get_action_link, complete_linked_action

app = FastAPI(
    title="CodeMaster AI Engine",
    description="Assistant local-first. Conversation, mémoire structurée et outils de lecture du workspace avec contrôle d'accès.",
    version="0.8.0",
)
app.include_router(advanced_router)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: str | None = None
    project_id: str | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    mode: str
    pending_actions: list[dict] = Field(default_factory=list)


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=300)
    path: str = Field(default="", max_length=500)


class ProjectRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=1000)
    root_path: str = Field(default="", max_length=500)


class ActionPreviewRequest(BaseModel):
    path: str = Field(min_length=1, max_length=500)
    content: str = Field(max_length=200000)


class ActionApplyRequest(BaseModel):
    confirmation_token: str = Field(min_length=20, max_length=200)


class TaskRequest(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    goal: str = Field(min_length=1, max_length=3000)
    steps: list[str] = Field(min_length=1, max_length=30)


class TaskStepRequest(BaseModel):
    status: str
    result: str = Field(default="", max_length=4000)


class CommandPreviewRequest(BaseModel):
    command: str
    package_name: str = Field(default="", max_length=100)


class CommandApplyRequest(BaseModel):
    confirmation_token: str = Field(min_length=20, max_length=200)


class WindowsApprovalRequest(BaseModel):
    confirmation_token: str = Field(min_length=20, max_length=200)


class WindowsRejectRequest(BaseModel):
    plan_id: str = Field(min_length=1, max_length=100)


class ImprovementRequest(BaseModel):
    path: str = Field(min_length=1, max_length=500)
    rationale: str = Field(min_length=1, max_length=2000)
    content: str = Field(max_length=200000)


class MemoryRequest(BaseModel):
    project_id: str | None = None
    category: str = Field(min_length=1, max_length=50)
    key: str = Field(min_length=1, max_length=150)
    value: str = Field(min_length=1, max_length=4000)
    source: str = Field(default="user", max_length=50)


@app.on_event("startup")
def startup() -> None:
    initialize()
    initialize_actions()
    initialize_tasks()
    initialize_commands()
    initialize_windows_agent()


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    interface_file = Path(__file__).resolve().parent.parent / "interface" / "index.html"
    return FileResponse(interface_file)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "application": "CodeMaster AI",
        "version": "0.8.0",
        "model": model_status()
    }


@app.get("/model/status")
def get_model_status() -> dict:
    return model_status()


@app.get("/security/policy")
def security_policy() -> dict:
    return describe_policy()


@app.get("/workspace")
def workspace_files(path: str = "") -> dict:
    try:
        result = list_workspace(path)
        log_event("workspace.list", {"path": path, "count": len(result["entries"])})
        return result
    except (WorkspaceAccessError, FileNotFoundError) as exc:
        log_event("workspace.list", {"path": path, "reason": str(exc)}, "denied")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/workspace/read")
def workspace_read(path: str) -> dict:
    try:
        result = read_workspace_file(path)
        log_event("workspace.read", {"path": path, "bytes": result["bytes"]})
        return result
    except (WorkspaceAccessError, FileNotFoundError) as exc:
        log_event("workspace.read", {"path": path, "reason": str(exc)}, "denied")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/workspace/search")
def workspace_search(request: SearchRequest) -> dict:
    try:
        result = search_workspace(request.query, request.path)
        log_event("workspace.search", {
            "query": request.query,
            "path": request.path,
            "matches": len(result["matches"])
        })
        return result
    except (WorkspaceAccessError, FileNotFoundError, ValueError) as exc:
        log_event("workspace.search", {"path": request.path, "reason": str(exc)}, "denied")
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@app.post("/actions/preview")
def action_preview(request: ActionPreviewRequest) -> dict:
    try:
        result = preview_write(request.path, request.content)
        log_event("action.preview", {
            "action_id": result["action_id"],
            "path": request.path,
            "operation": result["operation"]
        })
        return result
    except (ActionError, WorkspaceAccessError, FileNotFoundError) as exc:
        log_event("action.preview", {"path": request.path, "reason": str(exc)}, "denied")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/actions/pending")
def actions_pending() -> dict:
    items = []
    for item in list_pending_writes():
        link = get_action_link(item["action_id"])
        if link:
            item["orchestration_plan_id"] = link["plan_id"]
            item["orchestration_step_order"] = link["step_order"]
        items.append(item)
    return {"actions": items}


@app.post("/actions/apply")
def action_apply(request: ActionApplyRequest) -> dict:
    try:
        result = apply_write(request.confirmation_token)
        complete_linked_action(result["action_id"], "success", result.get("message", "Modification appliquée."))
        log_event("action.apply", {
            "action_id": result["action_id"],
            "path": result["path"],
            "backup_created": result["backup_created"]
        })
        return result
    except (ActionError, WorkspaceAccessError, FileNotFoundError, OSError) as exc:
        log_event("action.apply", {"reason": str(exc)}, "denied")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/actions/{action_id}/rollback")
def action_rollback(action_id: str) -> dict:
    try:
        result = rollback_write(action_id)
        log_event("action.rollback", result)
        return result
    except (ActionError, WorkspaceAccessError, FileNotFoundError, OSError) as exc:
        log_event("action.rollback", {"action_id": action_id, "reason": str(exc)}, "denied")
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@app.get("/tasks")
def tasks_list() -> dict:
    return {"tasks": list_tasks()}


@app.post("/tasks")
def tasks_create(request: TaskRequest) -> dict:
    try:
        task = create_task(request.title, request.goal, request.steps)
        log_event("task.create", {"task_id": task["id"], "steps": len(task["steps"])})
        return task
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/tasks/{task_id}")
def task_detail(task_id: str) -> dict:
    try:
        return get_task(task_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.patch("/tasks/{task_id}/steps/{step_order}")
def task_step_update(task_id: str, step_order: int, request: TaskStepRequest) -> dict:
    try:
        task = update_step(task_id, step_order, request.status, request.result)
        log_event("task.step", {"task_id": task_id, "step": step_order, "status": request.status})
        return task
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/commands/preview")
def command_preview(request: CommandPreviewRequest) -> dict:
    try:
        result = preview_command(request.command, request.package_name)
        log_event("command.preview", {"plan_id": result["plan_id"], "command": request.command})
        return result
    except ValueError as exc:
        log_event("command.preview", {"command": request.command, "reason": str(exc)}, "denied")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/commands/execute")
def command_execute(request: CommandApplyRequest) -> dict:
    try:
        result = execute_approved(request.confirmation_token)
        log_event("command.execute", {"command": result["command"], "status": result["status"]})
        return result
    except (ValueError, RuntimeError, OSError) as exc:
        log_event("command.execute", {"reason": str(exc)}, "denied")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/improvements/preview")
def improvement_preview(request: ImprovementRequest) -> dict:
    try:
        result = preview_write(request.path, request.content)
        result["rationale"] = request.rationale
        result["supervised_self_improvement"] = True
        log_event("improvement.preview", {
            "action_id": result["action_id"], "path": request.path,
            "rationale": request.rationale[:300]
        })
        return result
    except (ActionError, WorkspaceAccessError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@app.get("/windows/actions/pending")
def windows_pending() -> dict:
    actions = []
    for item in list_pending_actions():
        link = get_action_link(item["id"])
        if link:
            item["orchestration_plan_id"] = link["plan_id"]
            item["orchestration_step_order"] = link["step_order"]
        actions.append(item)
    return {"actions": actions}


@app.post("/windows/actions/approve")
def windows_approve(request: WindowsApprovalRequest) -> dict:
    try:
        result = approve_action(request.confirmation_token)
        complete_linked_action(
            result["plan_id"],
            "success" if result["status"] == "completed" else "failed",
            str(result.get("result", {}))
        )
        log_event("windows.action", {
            "plan_id": result["plan_id"],
            "action_type": result["action_type"],
            "status": result["status"]
        })
        return result
    except (ValueError, OSError) as exc:
        log_event("windows.action.approval", {"reason": str(exc)}, "denied")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/windows/actions/reject")
def windows_reject(request: WindowsRejectRequest) -> dict:
    try:
        result = reject_action(request.plan_id)
        complete_linked_action(request.plan_id, "failed", "Action refusée par l'utilisateur.")
        log_event("windows.action.reject", result)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/projects")
def projects_list() -> dict:
    return {"projects": list_projects()}


@app.post("/projects")
def projects_create(request: ProjectRequest) -> dict:
    try:
        target = resolve_workspace_path(request.root_path)
        if not target.exists() or not target.is_dir():
            raise WorkspaceAccessError("Le dossier du projet doit exister dans le workspace.")
        project = create_project(request.name, request.description, request.root_path)
        log_event("project.create", {"project_id": project["id"], "root_path": request.root_path})
        return project
    except WorkspaceAccessError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/memory")
def memory_list(project_id: str | None = None, limit: int = 100) -> dict:
    return {"memories": list_memories(project_id, limit)}


@app.post("/memory")
def memory_create(request: MemoryRequest) -> dict:
    try:
        item = add_memory(
            request.project_id, request.category, request.key, request.value, request.source
        )
        log_event("memory.create", {
            "memory_id": item["id"],
            "project_id": request.project_id,
            "category": request.category
        })
        return item
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=404, detail="Projet mémoire introuvable.") from exc


@app.put("/memory/{memory_id}")
def memory_update(memory_id: int, request: MemoryRequest) -> dict:
    if not update_memory(memory_id, request.category, request.key, request.value):
        raise HTTPException(status_code=404, detail="Mémoire introuvable.")
    log_event("memory.update", {"memory_id": memory_id, "category": request.category})
    return {"updated": True, "memory_id": memory_id}


@app.get("/memory/search")
def memory_search(q: str, project_id: str | None = None, limit: int = 50) -> dict:
    return {"memories": search_memories(q, project_id, limit)}


@app.delete("/memory/{memory_id}")
def memory_remove(memory_id: int) -> dict:
    deleted = delete_memory(memory_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Mémoire introuvable.")
    log_event("memory.delete", {"memory_id": memory_id})
    return {"deleted": True, "memory_id": memory_id}


@app.get("/audit")
def audit_log(limit: int = 50) -> dict:
    return {"events": recent_events(limit)}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    conversation_id = request.conversation_id or str(uuid4())
    history = get_history(conversation_id)
    memories = relevant_memories(request.message, request.project_id)
    if memories:
        memory_text = "\n".join(
            f"- [{item['category']}] {item['memory_key']}: {item['value']}"
            for item in memories
        )
        history.append({
            "role": "system",
            "content": "Contexte mémorisé pertinent. Utilise-le seulement s'il aide la demande actuelle ; ne l'invente pas et ne le révèle pas inutilement :\n" + memory_text
        })
    save_message(conversation_id, "user", request.message)
    history.append({"role": "user", "content": request.message})
    pending_actions = []
    try:
        reply, pending_actions = run_agent(history)
        mode = "local"
    except ModelUnavailable as exc:
        reply = (
            "Le moteur CodeMaster AI fonctionne, mais le modèle de langage n'est pas disponible. "
            f"Détail : {exc}"
        )
        mode = "setup"
    save_message(conversation_id, "assistant", reply)
    return ChatResponse(conversation_id=conversation_id, reply=reply, mode=mode, pending_actions=pending_actions)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=HOST, port=PORT, reload=False)
