from uuid import uuid4
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from config import HOST, PORT, WORKSPACE_DIR
from memory import initialize, save_message, get_history
from provider import generate_reply, model_status, ModelUnavailable
from workspace import list_workspace, read_workspace_file, search_workspace
from security import WorkspaceAccessError
from permissions import describe_policy
from audit import log_event, recent_events

app = FastAPI(
    title="CodeMaster AI Engine",
    description="Assistant local-first. Conversation, mémoire et outils de lecture du workspace avec contrôle d'accès.",
    version="0.2.0",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    mode: str


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=300)
    path: str = Field(default="", max_length=500)


@app.on_event("startup")
def startup() -> None:
    initialize()


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "application": "CodeMaster AI",
        "version": "0.2.0",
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


@app.get("/audit")
def audit_log(limit: int = 50) -> dict:
    return {"events": recent_events(limit)}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    conversation_id = request.conversation_id or str(uuid4())
    history = get_history(conversation_id)
    save_message(conversation_id, "user", request.message)
    history.append({"role": "user", "content": request.message})
    try:
        reply = generate_reply(history)
        mode = "local"
    except ModelUnavailable as exc:
        reply = (
            "Le moteur CodeMaster AI fonctionne, mais le modèle de langage n'est pas disponible. "
            f"Détail : {exc}"
        )
        mode = "setup"
    save_message(conversation_id, "assistant", reply)
    return ChatResponse(conversation_id=conversation_id, reply=reply, mode=mode)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=HOST, port=PORT, reload=False)
