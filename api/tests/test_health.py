"""Tests for API health endpoint."""

from fastapi.testclient import TestClient


def test_health_endpoint_returns_ok():
    """GET /api/health returns 200 OK with status: ok."""
    from api.main import app
    
    client = TestClient(app)
    response = client.get("/api/health")
    
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
