from uuid import uuid4
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
from config import HOST, PORT, API_KEY
import secrets
from memory import initialize, save_message, get_history
from provider import generate_reply, ModelUnavailable
from moov_lab import run_synthetic_scenario, format_report
from moov_security_testing import run_security_test_suite, format_security_test_report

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

@app.post("/lab/moov/test-suite")
def moov_lab_test_suite(authorization: str | None = Header(default=None)) -> dict:
    """Run defensive security checks against a local fictional ledger only."""
    require_api_auth(authorization)
    result = run_security_test_suite()
    return {"status": "completed", "result": result, "report": format_security_test_report(result)}


def should_run_moov_test_suite(message: str) -> bool:
    text = message.casefold()
    mentions_lab = "moovsecuritylab" in text or "moov money" in text or "moov tchad" in text
    asks_suite = any(term in text for term in (
        "suite de tests", "suite de test", "banc de tests", "tests complets",
        "lance tous les tests", "lancer tous les tests", "audit synthétique",
        "audit synthetique", "test suite"
    ))
    return mentions_lab and asks_suite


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
    lab_report = None
    lab_mode = None
    if should_run_moov_test_suite(request.message):
        lab_result = run_security_test_suite()
        lab_report = format_security_test_report(lab_result)
        lab_mode = "local_moov_test_suite"
        lab_context = (
            "Tu viens d'exécuter la suite MoovSecurityLab sur un registre fictif hors ligne. "
            "Explique les contrôles réussis et leurs limites. Ne prétends jamais avoir testé Moov Money "
            "ou le réseau opérateur. N'ajoute aucune procédure d'exploitation d'un système réel.\n\n"
            + lab_report
        )
        model_history = [{"role": "system", "content": lab_context}, *history]
    elif should_run_moov_demo(request.message):
        lab_result = run_synthetic_scenario()
        lab_report = format_report(lab_result)
        lab_mode = "local_moov_lab"
        lab_context = (
            "Tu viens d'exécuter MoovSecurityLab dans son simulateur fictif hors ligne. "
            "Explique les résultats, distingue clairement le modèle vulnérable fictif du modèle "
            "corrigé, puis présente les protections. Ne prétends jamais avoir testé Moov Money "
            "ou le réseau opérateur. N'ajoute aucune procédure d'exploitation d'un système réel.\n\n"
            + lab_report
        )
        model_history = [{"role": "system", "content": lab_context}, *history]
    else:
        model_history = history

    try:
        reply = generate_reply(model_history)
        mode = lab_mode or "local"
        if lab_result is not None and "MOOVSECURITYLAB" not in reply.upper():
            reply = lab_report + "\n\nAnalyse CodeMaster :\n" + reply
    except ModelUnavailable as exc:
        if lab_result is not None:
            reply = lab_report + (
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
