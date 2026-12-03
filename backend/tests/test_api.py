from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_cors_allows_vite_loopback_origin() -> None:
    response = client.options(
        "/api/health",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"


def test_chat_rejects_blank_question_without_provider_calls() -> None:
    response = client.post("/api/chat", json={"question": "   "})

    assert response.status_code == 422
    assert response.json()["detail"] == "Question cannot be blank."


def test_chat_rejects_empty_document_selection() -> None:
    response = client.post("/api/chat", json={"question": "What changed?", "document_ids": []})

    assert response.status_code == 422