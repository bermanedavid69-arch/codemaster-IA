from uuid import uuid4
import sqlite3
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from config import HOST, PORT
from memory import (
    initialize, save_message, get_history, create_project, list_projects,
    add_memory, list_memories, delete_memory, relevant_memories
)
from provider import model_status, ModelUnavailable
from agent import run_agent
from workspace import list_workspace, read_workspace_file, search_workspace
from security import WorkspaceAccessError, resolve_workspace_path
from permissions import describe_policy
from audit import log_event, recent_events
from actions import ActionError, initialize_actions, preview_write, apply_write, rollback_write

app = FastAPI(
    title="CodeMaster AI Engine",
    description="Assistant local-first. Conversation, mémoire structurée et outils de lecture du workspace avec contrôle d'accès.",
    version="0.3.0",
)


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


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    interface_file = Path(__file__).resolve().parent.parent / "interface" / "index.html"
    return FileResponse(interface_file)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "application": "CodeMaster AI",
        "version": "0.3.0",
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


@app.post("/actions/apply")
def action_apply(request: ActionApplyRequest) -> dict:
    try:
        result = apply_write(request.confirmation_token)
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
