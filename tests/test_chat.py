from unittest.mock import patch
from fastapi.testclient import TestClient

def test_chat_direct_calculation(client: TestClient):
    payload = {
        "message": "Calculate (17 * 23) + sqrt(81)",
        "mode": "auto",
        "effort": "balanced"
    }
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "400" in data["reply"]
    assert data["selected_role"] == "Code Specialist"
    assert len(data["trace"]) > 0

def test_chat_persistence(client: TestClient):
    payload1 = {
        "message": "Calculate 10 + 20",
        "mode": "auto"
    }
    res1 = client.post("/api/chat", json=payload1)
    assert res1.status_code == 200
    conv_id = res1.json()["conversation_id"]

    res_conv = client.get(f"/api/conversations/{conv_id}")
    assert res_conv.status_code == 200
    conv_data = res_conv.json()
    assert len(conv_data["messages"]) >= 2

def test_chat_offline_ollama_fallback(client: TestClient):
    with patch("app.services.ollama_client.OllamaClient.chat", side_effect=RuntimeError("Cannot connect to Ollama")):
        payload = {
            "message": "Explain quantum computing in detail",
            "mode": "chat"
        }
        res = client.post("/api/chat", json=payload)
        assert res.status_code == 200 or res.status_code == 503
