from uuid import uuid4
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
from config import HOST, PORT, API_KEY
import secrets
from memory import initialize, save_message, get_history
from provider import generate_reply, ModelUnavailable
from moov_lab import run_synthetic_scenario, format_report

app = FastAPI(
    title="CodeMaster AI Engine",
    description="Moteur local-first de CodeMaster AI avec laboratoire financier synthétique hors ligne.",
    version="0.2.0",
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
    return {"status": "ok", "application": "CodeMaster AI", "version": "0.2.0"}


def require_api_auth(authorization: str | None) -> None:
    if API_KEY:
        supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
        if not secrets.compare_digest(supplied, API_KEY):
            raise HTTPException(status_code=401, detail="Authentification API invalide.")


@app.post("/lab/moov/demo")
def moov_lab_demo(authorization: str | None = Header(default=None)) -> dict:
    """Run the deterministic offline-only fictional ledger scenario."""
    require_api_auth(authorization)
    result = run_synthetic_scenario()
    return {"status": "completed", "result": result, "report": format_report(result)}


def should_run_moov_demo(message: str) -> bool:
    text = message.casefold()
    mentions_lab = "moovsecuritylab" in text or "moov money" in text or "moov tchad" in text
    asks_demo = any(term in text for term in (
        "démonstration", "demonstration", "lance le test", "lancer le test",
        "scénario synthétique", "scenario synthetique", "test laboratoire",
        "simule la fraude", "simuler la fraude"
    ))
    return mentions_lab and asks_demo


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, authorization: str | None = Header(default=None)) -> ChatResponse:
    require_api_auth(authorization)
    conversation_id = request.conversation_id or str(uuid4())
    history = get_history(conversation_id)
    save_message(conversation_id, "user", request.message)
    history.append({"role": "user", "content": request.message})

    lab_result = None
    if should_run_moov_demo(request.message):
        lab_result = run_synthetic_scenario()
        lab_context = (
            "Tu viens d'exécuter MoovSecurityLab dans son simulateur fictif hors ligne. "
            "Explique les résultats, distingue clairement le modèle vulnérable fictif du modèle "
            "corrigé, puis présente les protections. Ne prétends jamais avoir testé Moov Money "
            "ou le réseau opérateur. N'ajoute aucune procédure d'exploitation d'un système réel.\n\n"
            + format_report(lab_result)
        )
        model_history = [{"role": "system", "content": lab_context}, *history]
    else:
        model_history = history

    try:
        reply = generate_reply(model_history)
        mode = "local_moov_lab" if lab_result is not None else "local"
        if lab_result is not None and "MOOVSECURITYLAB" not in reply.upper():
            reply = format_report(lab_result) + "\n\nAnalyse CodeMaster :\n" + reply
    except ModelUnavailable as exc:
        if lab_result is not None:
            reply = format_report(lab_result) + (
                "\n\nLe scénario a bien été exécuté par le moteur du laboratoire. "
                "Le modèle conversationnel n'est pas connecté pour approfondir l'explication."
            )
            mode = "synthetic_lab_no_model"
        else:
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
