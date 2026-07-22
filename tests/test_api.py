import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "LibAPI"
    assert "database" in data

def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "LibAPI"
    assert data["version"] == "1.1.0"

def test_unauthorized_access_protected_route():
    response = client.get("/patrons/search?query=test")
    assert response.status_code == 401
    assert "Invalid or missing API key" in response.json()["detail"]

def test_rate_limit_headers():
    response = client.get("/health")
    assert response.status_code == 200
    # Health check exempt from rate limiting
    assert "X-RateLimit-Limit" not in response.headers
