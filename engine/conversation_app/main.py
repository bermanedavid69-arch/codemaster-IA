from __future__ import annotations

import os
import sqlite3
import uuid
from pathlib import Path
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

APP_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("CODEMASTER_DB", str(APP_DIR / "codemaster.sqlite3")))
SYSTEM_PROMPT = os.getenv(
    "CODEMASTER_SYSTEM_PROMPT",
    "Tu es CodeMaster AI, un assistant généraliste utile, direct et honnête. "
    "Réponds dans la langue de l'utilisateur. Distingue les faits des hypothèses. "
    "Tu peux discuter de sujets variés, y compris la cybersécurité et les sujets sensibles. "
    "Une discussion n'autorise jamais une action sur un système. Ne prétends jamais avoir "
    "exécuté une action ou vérifié un résultat si ce n'est pas le cas."
)

app = FastAPI(title="CodeMaster AI Conversation Engine", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CODEMASTER_CORS_ORIGINS", "http://127.0.0.1:3000,http://localhost:3000").split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: str | None = None
    mode: Literal["auto", "local", "cloud"] = "auto"


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    provider: str
    model: str


def connect_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.execute(
        "CREATE TABLE IF NOT EXISTS messages ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL, "
        "role TEXT NOT NULL, content TEXT NOT NULL, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)"
    )
    db.execute("CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, id)")
    db.commit()
    return db


def get_history(conversation_id: str, limit: int = 20) -> list[dict[str, str]]:
    with connect_db() as db:
        rows = db.execute(
            "SELECT role, content FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT ?",
            (conversation_id, limit),
        ).fetchall()
    return [{"role": role, "content": content} for role, content in reversed(rows)]


def save_message(conversation_id: str, role: str, content: str) -> None:
    with connect_db() as db:
        db.execute(
            "INSERT INTO messages(conversation_id, role, content) VALUES (?, ?, ?)",
            (conversation_id, role, content),
        )
        db.commit()


async def ollama_chat(messages: list[dict[str, str]]) -> tuple[str, str]:
    base = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    model = os.getenv("OLLAMA_CHAT_MODEL", "qwen2.5:1.5b")
    timeout = float(os.getenv("CODEMASTER_MODEL_TIMEOUT", "180"))
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            f"{base}/api/chat",
            json={"model": model, "messages": messages, "stream": False},
        )
    response.raise_for_status()
    data = response.json()
    reply = (data.get("message") or {}).get("content", "").strip()
    if not reply:
        raise RuntimeError("Le modèle local a renvoyé une réponse vide.")
    return reply, model


async def cloud_chat(messages: list[dict[str, str]]) -> tuple[str, str]:
    api_key = os.getenv("CODEMASTER_CLOUD_API_KEY", "").strip()
    base = os.getenv("CODEMASTER_CLOUD_BASE_URL", "").strip().rstrip("/")
    model = os.getenv("CODEMASTER_CLOUD_MODEL", "").strip()
    if not api_key or not base or not model:
        raise RuntimeError(
            "Le fournisseur cloud n'est pas configuré. Définis CODEMASTER_CLOUD_API_KEY, "
            "CODEMASTER_CLOUD_BASE_URL et CODEMASTER_CLOUD_MODEL."
        )
    timeout = float(os.getenv("CODEMASTER_MODEL_TIMEOUT", "180"))
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={"model": model, "messages": messages, "stream": False},
        )
    response.raise_for_status()
    data = response.json()
    choices = data.get("choices") or []
    reply = choices[0].get("message", {}).get("content", "").strip() if choices else ""
    if not reply:
        raise RuntimeError("Le fournisseur cloud a renvoyé une réponse vide.")
    return reply, model


async def generate(messages: list[dict[str, str]], mode: str) -> tuple[str, str, str]:
    if mode == "local":
        reply, model = await ollama_chat(messages)
        return reply, "ollama", model
    if mode == "cloud":
        reply, model = await cloud_chat(messages)
        return reply, "cloud", model

    try:
        reply, model = await ollama_chat(messages)
        return reply, "ollama", model
    except (httpx.HTTPError, RuntimeError, KeyError, ValueError) as local_error:
        if not os.getenv("CODEMASTER_CLOUD_API_KEY"):
            raise RuntimeError(
                f"Modèle local indisponible ({local_error}). Le mode automatique ne peut pas "
                "basculer vers le cloud car aucune clé cloud n'est configurée."
            ) from local_error
        reply, model = await cloud_chat(messages)
        return reply, "cloud", model


@app.on_event("startup")
async def startup() -> None:
    connect_db()


@app.get("/api/health")
async def health() -> dict[str, object]:
    local_model = os.getenv("OLLAMA_CHAT_MODEL", "qwen2.5:1.5b")
    local_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    local_available = False
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            response = await client.get(f"{local_url}/api/tags")
            response.raise_for_status()
            models = [item.get("name") for item in response.json().get("models", [])]
            local_available = any(name == local_model or name.startswith(local_model + ":") for name in models)
    except (httpx.HTTPError, ValueError):
        models = []
    return {
        "status": "ok",
        "engine": "CodeMaster AI",
        "local_provider_reachable": local_available,
        "local_model": local_model,
        "installed_models": models,
        "cloud_configured": bool(
            os.getenv("CODEMASTER_CLOUD_API_KEY")
            and os.getenv("CODEMASTER_CLOUD_BASE_URL")
            and os.getenv("CODEMASTER_CLOUD_MODEL")
        ),
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="Le message ne peut pas être vide.")
    conversation_id = request.conversation_id or str(uuid.uuid4())
    history = get_history(conversation_id)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history, {"role": "user", "content": message}]
    try:
        reply, provider, model = await generate(messages, request.mode)
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="Le modèle met trop de temps à répondre.") from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"Le fournisseur IA a répondu avec HTTP {exc.response.status_code}.") from exc
    except (httpx.HTTPError, RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    save_message(conversation_id, "user", message)
    save_message(conversation_id, "assistant", reply)
    return ChatResponse(
        conversation_id=conversation_id,
        reply=reply,
        provider=provider,
        model=model,
    )
