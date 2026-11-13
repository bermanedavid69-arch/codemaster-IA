from fastapi.testclient import TestClient

import main
from main import app


def test_chat_calls_real_provider_and_returns_reply(monkeypatch):
    calls = {}

    def fake_generate(messages, mode):
        calls["messages"] = messages
        calls["mode"] = mode
        return "Bonjour, je suis CodeMaster.", "local"

    monkeypatch.setattr(main, "generate_reply", fake_generate)
    monkeypatch.setattr(main, "get_history", lambda conversation_id: [])
    saved = []
    monkeypatch.setattr(main, "save_message", lambda conversation_id, role, content: saved.append((role, content)))

    with TestClient(app) as client:
        response = client.post("/chat", json={"message": "Bonjour", "mode": "local"})

    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "Bonjour, je suis CodeMaster."
    assert body["mode"] == "local"
    assert body["model"]
    assert calls["mode"] == "local"
    assert calls["messages"] == [{"role": "user", "content": "Bonjour"}]
    assert [item[0] for item in saved] == ["user", "assistant"]


def test_chat_preserves_conversation_id(monkeypatch):
    monkeypatch.setattr(main, "get_history", lambda conversation_id: [{"role": "user", "content": "Salut"}])
    monkeypatch.setattr(main, "generate_reply", lambda messages, mode: ("Je m'en souviens.", "local"))
    monkeypatch.setattr(main, "save_message", lambda *args: None)

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={"message": "Que viens-je de dire ?", "conversation_id": "conversation-test", "mode": "local"},
        )

    assert response.status_code == 200
    assert response.json()["conversation_id"] == "conversation-test"
    assert response.json()["reply"] == "Je m'en souviens."


def test_chat_reports_model_unavailable(monkeypatch):
    def unavailable(messages, mode):
        raise main.ModelUnavailable("Modèle non configuré")

    monkeypatch.setattr(main, "get_history", lambda conversation_id: [])
    monkeypatch.setattr(main, "generate_reply", unavailable)

    with TestClient(app) as client:
        response = client.post("/chat", json={"message": "Bonjour"})

    assert response.status_code == 503
    assert "Modèle non configuré" in response.json()["detail"]
