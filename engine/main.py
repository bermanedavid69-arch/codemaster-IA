from uuid import uuid4
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator
from config import HOST, PORT
from memory import initialize, save_message, get_history
from conversation import build_messages
from provider import generate_reply, provider_health, ModelUnavailable
from cybersecurity import CYBERSECURITY_SYSTEM_PROMPT, ROADMAP, cybersecurity_profile, analyze_security_log
from expertise import build_expertise_context, expertise_profile, search_cases
from learning import (
    initialize_learning, start_background_learning, get_config, set_config,
    run_research, retrieve_knowledge, build_knowledge_context,
    owner_policy_prompt, DEFAULT_SETTINGS, DEFAULT_OWNER_POLICY,
)

app = FastAPI(
    title="CodeMaster AI Engine",
    description="Assistant conversationnel local-first avec recherche documentaire autonome configurable.",
    version="0.3.0",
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


class LearningSettings(BaseModel):
    enabled: bool = True
    interval_seconds: int = Field(default=43200, ge=3600, le=604800)
    topics: list[str] = Field(default_factory=lambda: DEFAULT_SETTINGS["topics"], max_length=10)
    max_results_per_topic: int = Field(default=3, ge=1, le=10)
    fetch_full_pages: bool = True


class OwnerPolicy(BaseModel):
    discussion_mode: str = "open"
    blocked_discussion_topics: list[str] = Field(default_factory=list, max_length=100)
    custom_instructions: str = Field(default="", max_length=4000)
    blocked_computer_actions: list[str] = Field(default_factory=list, max_length=100)


class ResearchRequest(BaseModel):
    topics: list[str] = Field(min_length=1, max_length=10)


@app.on_event("startup")
def startup() -> None:
    initialize()
    initialize_learning()
    start_background_learning()


@app.get("/health")
def health() -> dict:
    model = provider_health()
    return {
        "status": "ok",
        "application": "CodeMaster AI",
        "version": "0.3.0",
        "conversation": "ready",
        "provider": model,
        "online_learning": get_config("settings", DEFAULT_SETTINGS),
    }


@app.get("/learning/settings")
def read_learning_settings():
    return get_config("settings", DEFAULT_SETTINGS)


@app.put("/learning/settings")
def update_learning_settings(settings: LearningSettings):
    value = settings.model_dump()
    set_config("settings", value)
    return {"saved": True, "settings": value}


@app.post("/learning/research")
def research_now(request: ResearchRequest):
    return {"results": run_research(request.topics)}


@app.get("/learning/sources")
def list_learning_sources(limit: int = 50):
    limit = max(1, min(limit, 200))
    from learning import _connect
    with _connect() as db:
        rows = db.execute("SELECT id,url,title,topic,fetched_at,"
                          "length(content) AS content_length FROM web_knowledge "
                          "ORDER BY fetched_at DESC LIMIT ?", (limit,)).fetchall()
    return {"sources": [dict(row) for row in rows]}


@app.get("/learning/search")
def search_learning(query: str, limit: int = 5):
    from learning import retrieve_knowledge
    return {"results": retrieve_knowledge(query, max(1, min(limit, 10)))}


@app.get("/learning/policy")
def read_owner_policy():
    return get_config("owner_policy", DEFAULT_OWNER_POLICY)


@app.put("/learning/policy")
def update_owner_policy(policy: OwnerPolicy):
    value = policy.model_dump()
    if value["discussion_mode"] != "open":
        raise HTTPException(status_code=400, detail="Le mode de discussion doit rester 'open'; utilise la liste des sujets interdits pour tes choix.")
    set_config("owner_policy", value)
    return {"saved": True, "policy": value}


@app.get("/cybersecurity/profile")
def cybersecurity_info():
    return cybersecurity_profile()


@app.get("/cybersecurity/roadmap")
def cybersecurity_roadmap():
    return {"roadmap": ROADMAP}


@app.get("/cybersecurity/expertise")
def cybersecurity_expertise():
    return expertise_profile()


@app.get("/cybersecurity/expertise/search")
def cybersecurity_expertise_search(query: str, limit: int = 3):
    if not query.strip():
        raise HTTPException(status_code=400, detail="La requête ne peut pas être vide.")
    return {"results": search_cases(query, max(1, min(limit, 5)))}


class LogAnalysisRequest(BaseModel):
    content: str = Field(min_length=1, max_length=500000)


@app.post("/cybersecurity/analyze-log")
def cybersecurity_log_analysis(request: LogAnalysisRequest):
    return analyze_security_log(request.content)


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    conversation_id = request.conversation_id or str(uuid4())
    history = get_history(conversation_id)
    history.append({"role": "user", "content": request.message})
    messages = build_messages(history)
    messages[0]["content"] += "\n\n" + CYBERSECURITY_SYSTEM_PROMPT + "\n\n" + owner_policy_prompt()
    expertise = build_expertise_context(request.message, limit=2)
    if expertise:
        messages.insert(1, {"role": "system", "content": expertise})
    knowledge = build_knowledge_context(request.message)
    if knowledge:
        messages.insert(2 if expertise else 1, {"role": "system", "content": knowledge})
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
