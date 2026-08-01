"""Tests for settings validation at API layer (Issue #022)."""

from fastapi.testclient import TestClient
from unittest.mock import patch


def test_upload_rejects_unknown_model():
    """POST /api/upload rejects unknown model with HTTP 400 and 'Unknown model' message."""
    from backend.main import app
    
    client = TestClient(app)
    
    response = client.post(
        "/api/upload",
        files={"file": ("test.wav", b"fake-wav-data", "audio/wav")},
        data={"model": "unknown-model"}
    )
    
    assert response.status_code == 400
    assert "Unknown model" in response.json()["detail"]


def test_upload_rejects_num_speakers_less_than_1():
    """POST /api/upload rejects num_speakers < 1 with HTTP 400 and range message."""
    from backend.main import app
    
    client = TestClient(app)
    
    response = client.post(
        "/api/upload",
        files={"file": ("test.wav", b"fake-wav-data", "audio/wav")},
        data={"num_speakers": 0}
    )
    
    assert response.status_code == 400
    assert "num_speakers" in response.json()["detail"].lower()
    assert "1" in response.json()["detail"]


def test_upload_rejects_num_speakers_greater_than_10():
    """POST /api/upload rejects num_speakers > 10 with HTTP 400 and range message."""
    from backend.main import app
    
    client = TestClient(app)
    
    response = client.post(
        "/api/upload",
        files={"file": ("test.wav", b"fake-wav-data", "audio/wav")},
        data={"num_speakers": 11}
    )
    
    assert response.status_code == 400
    assert "num_speakers" in response.json()["detail"].lower()
    assert "10" in response.json()["detail"]


def test_upload_accepts_valid_settings():
    """POST /api/upload accepts valid model and num_speakers without validation errors."""
    from backend.main import app
    
    client = TestClient(app)
    
    with patch("backend.main._validate_audio_file", return_value=True):
        response = client.post(
            "/api/upload",
            files={"file": ("test.wav", b"fake-wav-data", "audio/wav")},
            data={"model": "openai/whisper-large-v3-turbo", "num_speakers": 2}
        )
    
    assert response.status_code == 200
    assert response.headers.get("content-type", "").startswith("text/event-stream")



