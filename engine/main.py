from uuid import uuid4
from urllib.error import HTTPError, URLError

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from config import HOST, PORT, CLOUD_API_KEY, CLOUD_BASE_URL, CLOUD_MODEL, OLLAMA_MODEL
from memory import initialize, save_message, get_history
from provider import generate_reply, ModelUnavailable

app = FastAPI(
    title="CodeMaster AI Engine",
    description="Moteur conversationnel hybride local/cloud de CodeMaster AI.",
    version="0.2.0",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: str | None = None
    mode: str = Field(default="auto", pattern="^(auto|local|cloud)$")


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    mode: str
    model: str


@app.on_event("startup")
def startup() -> None:
    initialize()


@app.get("/health")
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "application": "CodeMaster AI",
        "version": "0.2.0",
        "local_model_configured": bool(OLLAMA_MODEL),
        "local_model": OLLAMA_MODEL or None,
        "cloud_configured": bool(CLOUD_BASE_URL and CLOUD_API_KEY and CLOUD_MODEL),
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    conversation_id = request.conversation_id or str(uuid4())
    history = get_history(conversation_id)
    history.append({"role": "user", "content": request.message.strip()})
    try:
        reply, provider = generate_reply(history, request.mode)
    except ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        raise HTTPException(status_code=502, detail=f"Erreur du fournisseur IA : {exc}") from exc

    save_message(conversation_id, "user", request.message.strip())
    save_message(conversation_id, "assistant", reply)
    model = OLLAMA_MODEL if provider == "local" else CLOUD_MODEL
    return ChatResponse(conversation_id=conversation_id, reply=reply, mode=provider, model=model)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=HOST, port=PORT, reload=False)
