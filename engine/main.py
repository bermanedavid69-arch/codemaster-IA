from uuid import uuid4
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
from config import HOST, PORT, API_KEY
import secrets
from memory import initialize, save_message, get_history
from provider import generate_reply, ModelUnavailable

app = FastAPI(
    title="CodeMaster AI Engine",
    description="Moteur local-first de CodeMaster AI. Les modifications de fichiers et l'exécution de code ne sont pas encore activées.",
    version="0.1.0",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    mode: str


@app.on_event("startup")
def startup() -> None:
    initialize()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "application": "CodeMaster AI", "version": "0.1.0"}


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
        reply = generate_reply(history)
        mode = "local"
    except ModelUnavailable as exc:
        reply = (
            "Le moteur CodeMaster AI fonctionne, mais aucun modèle de langage n'est encore connecté. "
            f"Détail : {exc}"
        )
        mode = "setup"
    save_message(conversation_id, "assistant", reply)
    return ChatResponse(conversation_id=conversation_id, reply=reply, mode=mode)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=HOST, port=PORT, reload=False)
