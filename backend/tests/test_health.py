"""Tests for API health endpoint."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_health_endpoint_returns_ok():
    """GET /api/health returns 200 OK with status: ok.
    
    Requires GPU to be available. Run with: pytest -m integration
    """
    from backend.main import app
    
    client = TestClient(app)
    response = client.get("/api/health")
    
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
