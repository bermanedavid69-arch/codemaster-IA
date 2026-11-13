from uuid import uuid4
from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator
from config import HOST, PORT
from memory import initialize, save_message, get_history
from conversation import build_messages
from provider import generate_reply, provider_health, ModelUnavailable

app = FastAPI(
    title="CodeMaster AI Engine",
    description="Assistant conversationnel local-first. Les actions sur l'ordinateur restent désactivées tant qu'elles ne sont pas explicitement implémentées et autorisées.",
    version="0.2.1",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: str | None = None

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Le message ne peut pas être vide.")
        return value


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    mode: str


@app.on_event("startup")
def startup() -> None:
    initialize()


@app.get("/health")
def health() -> dict:
    model = provider_health()
    return {
        "status": "ok",
        "application": "CodeMaster AI",
        "version": "0.2.1",
        "conversation": "ready",
        "provider": model,
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    conversation_id = request.conversation_id or str(uuid4())
    history = get_history(conversation_id)
    history.append({"role": "user", "content": request.message})
    messages = build_messages(history)
    save_message(conversation_id, "user", request.message)

    try:
        reply = generate_reply(messages)
        mode = "local"
        save_message(conversation_id, "assistant", reply)
    except ModelUnavailable as exc:
        reply = (
            "Je ne peux pas générer de réponse pour le moment : le modèle local n'est pas disponible. "
            f"{exc}"
        )
        mode = "setup"

    return ChatResponse(conversation_id=conversation_id, reply=reply, mode=mode)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=HOST, port=PORT, reload=False)
