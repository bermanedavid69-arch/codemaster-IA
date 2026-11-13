from uuid import uuid4
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator
from config import HOST, PORT
from memory import initialize, save_message, get_history
from conversation import build_messages
from provider import generate_reply, provider_health, ModelUnavailable
from cybersecurity import CYBERSECURITY_SYSTEM_PROMPT, ROADMAP, cybersecurity_profile, analyze_security_log
from expertise import build_expertise_context, expertise_profile, search_cases
from gpu_training import gpu_training_status, read_gpu_config, save_gpu_config
from diagnostics import local_system_diagnostics
from device_actions import handle_device_action
from learning import (
    initialize_learning, start_background_learning, get_config, set_config,
    run_research, retrieve_knowledge, build_knowledge_context,
    owner_policy_prompt, DEFAULT_SETTINGS, DEFAULT_OWNER_POLICY,
)
from study import (initialize_study, create_study, get_study, list_studies, build_study_context, extract_study_topic, resume_pending_studies, submit_study_attempt, list_study_attempts)

app = FastAPI(
    title="CodeMaster AI Engine",
    description="Assistant conversationnel local-first avec recherche documentaire autonome configurable.",
    version="0.3.1",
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


class StudyRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=180)
    depth: str = "expert"

    @field_validator("topic")
    @classmethod
    def clean_topic(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("Le sujet ne peut pas être vide.")
        return value

    @field_validator("depth")
    @classmethod
    def valid_depth(cls, value: str) -> str:
        if value not in {"introductory", "intermediate", "advanced", "expert"}:
            raise ValueError("Niveau accepté : introductory, intermediate, advanced ou expert.")
        return value


class StudyAttempt(BaseModel):
    answers: list[int] = Field(min_length=5, max_length=10)


class GPUTrainingSettings(BaseModel):
    daily_target_hours: int = Field(default=3, ge=1, le=3)
    provider_readiness_checks: bool = True
    automatic_launch: bool = False
    automatic_paid_fallback: bool = False
    providers: list[str] = Field(default_factory=lambda: ["kaggle", "google_colab"], min_length=1, max_length=2)

    @field_validator("providers")
    @classmethod
    def supported_gpu_providers(cls, value: list[str]) -> list[str]:
        allowed = {"kaggle", "google_colab"}
        if any(provider not in allowed for provider in value):
            raise ValueError("Fournisseur GPU non pris en charge.")
        return value


@app.on_event("startup")
def startup() -> None:
    initialize()
    initialize_learning()
    initialize_study()
    resume_pending_studies()
    start_background_learning()


@app.get("/health")
def health() -> dict:
    model = provider_health()
    return {
        "status": "ok",
        "application": "CodeMaster AI",
        "version": "0.3.1",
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


@app.post("/learning/study")
def start_study(request: StudyRequest):
    try:
        return create_study(request.topic, request.depth)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/learning/studies")
def read_studies(limit: int = 30):
    return {"studies": list_studies(limit)}


@app.get("/learning/studies/{study_id}")
def read_study(study_id: str):
    result = get_study(study_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Projet d'étude introuvable.")
    return result


@app.get("/learning/studies/{study_id}/attempts")
def read_study_attempts(study_id: str):
    if get_study(study_id) is None:
        raise HTTPException(status_code=404, detail="Projet d'étude introuvable.")
    return {"attempts": list_study_attempts(study_id)}


@app.post("/learning/studies/{study_id}/attempt")
def submit_study(study_id: str, attempt: StudyAttempt):
    try:
        return submit_study_attempt(study_id, attempt.answers)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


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


@app.get("/diagnostics/local")
def local_diagnostics():
    return local_system_diagnostics()


@app.get("/training/gpu/status")
def training_gpu_status():
    return gpu_training_status()


@app.put("/training/gpu/settings")
def update_training_gpu_settings(settings: GPUTrainingSettings):
    if settings.automatic_launch or settings.automatic_paid_fallback:
        raise HTTPException(
            status_code=400,
            detail="Le lancement distant et tout recours payant restent désactivés tant que les adaptateurs fournisseurs ne sont pas implémentés et testés.",
        )
    value = settings.model_dump()
    value.update({"max_daily_hours": 3, "max_cost": 0, "checkpoint_before_session_end": True, "require_account_authorization": True})
    save_gpu_config(value)
    return {"saved": True, "settings": read_gpu_config(), "status": gpu_training_status()}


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
    save_message(conversation_id, "user", request.message)

    action_reply = handle_device_action(conversation_id, request.message)
    if action_reply is not None:
        save_message(conversation_id, "assistant", action_reply)
        return ChatResponse(conversation_id=conversation_id, reply=action_reply, mode="action")

    requested_topic = extract_study_topic(request.message)
    if requested_topic:
        try:
            project = create_study(requested_topic, "expert")
            reply = (
                f"J'ai lancé l'étude approfondie de « {requested_topic} ». "
                f"Je vais rechercher des sources, préparer un parcours structuré et conserver le cours. "
                f"Identifiant du projet : {project['id']}. "
                f"Tu peux suivre son avancement dans l'onglet Apprentissage."
            )
            save_message(conversation_id, "assistant", reply)
            return ChatResponse(conversation_id=conversation_id, reply=reply, mode="learning")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    messages = build_messages(history)
    messages[0]["content"] += "\n\n" + CYBERSECURITY_SYSTEM_PROMPT + "\n\n" + owner_policy_prompt()
    expertise = build_expertise_context(request.message, limit=2)
    if expertise:
        messages.insert(1, {"role": "system", "content": expertise})
    knowledge = build_knowledge_context(request.message)
    if knowledge:
        messages.insert(2 if expertise else 1, {"role": "system", "content": knowledge})
    study_context = build_study_context(request.message)
    if study_context:
        messages.insert(3 if expertise and knowledge else 2 if expertise or knowledge else 1,
                        {"role": "system", "content": study_context})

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
