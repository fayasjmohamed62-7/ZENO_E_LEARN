import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient

def test_health_online(client: TestClient):
    mock_status = {
        "connected": True,
        "model_available": True,
        "model_name": "qwen2.5:7b",
        "models_found": ["qwen2.5:7b"],
        "status": "ready",
        "detail": "Ollama connected and model ready"
    }
    with patch("app.services.ollama_client.OllamaClient.check_health", return_value=mock_status):
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ready"
        assert data["ollama_connected"] is True
        assert data["model_available"] is True

def test_health_offline(client: TestClient):
    mock_status = {
        "connected": False,
        "model_available": False,
        "model_name": "qwen2.5:7b",
        "status": "offline",
        "detail": "Cannot connect to Ollama"
    }
    with patch("app.services.ollama_client.OllamaClient.check_health", return_value=mock_status):
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "offline"
        assert data["ollama_connected"] is False

def test_capabilities(client: TestClient):
    response = client.get("/api/capabilities")
    assert response.status_code == 200
    data = response.json()
    assert "roles" in data
    assert "tools" in data
    assert any(t["name"] == "calculator" for t in data["tools"])
    assert any(t["name"] == "clock" for t in data["tools"])
