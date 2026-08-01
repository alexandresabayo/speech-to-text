"""Tests for API upload endpoint.

HTTP endpoint contract tests verify the /api/upload endpoint behavior.
Heavily-mocked internal tests have been moved to test_upload_pipeline.py
which tests TranscriptionPipeline directly using RecordingProgressReporter.
"""

from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock


def test_upload_sse_returns_event_stream():
    """POST /api/upload returns SSE event stream."""
    from backend.main import app
    
    client = TestClient(app)
    
    # Mock _validate_audio_file to avoid real file validation
    with patch("backend.main._validate_audio_file", return_value=True):
        response = client.post(
            "/api/upload",
            files={"file": ("test.wav", b"fake-wav-data", "audio/wav")}
        )
    
    assert response.status_code == 200
    content_type = response.headers.get("content-type", "")
    assert content_type.startswith("text/event-stream")


def test_upload_rejects_non_audio_file():
    """POST /api/upload rejects non-audio files with 400."""
    from backend.main import app
    
    client = TestClient(app)
    
    response = client.post(
        "/api/upload",
        files={"file": ("test.txt", b"fake-text-data", "text/plain")}
    )
    
    assert response.status_code == 400


def test_upload_rejects_empty_file():
    """POST /api/upload rejects empty file with error status."""
    from backend.main import app
    
    client = TestClient(app)
    
    response = client.post("/api/upload", files={"file": ("", b"", "")})
    
    assert response.status_code in [400, 422]  # FastAPI returns 422 for missing required field


# =============================================================================
# SSE Streaming Tests - HTTP Endpoint Contract (#016)
# =============================================================================


def test_upload_sse_returns_event_stream_content_type():
    """POST /api/upload with Accept: text/event-stream returns Content-Type: text/event-stream."""
    from backend.main import app
    
    client = TestClient(app)
    
    with patch("backend.main._validate_audio_file", return_value=True):
        response = client.post(
            "/api/upload",
            files={"file": ("test.wav", b"fake-wav-data", "audio/wav")},
            headers={"Accept": "text/event-stream"}
        )
    
    assert response.status_code == 200
    content_type = response.headers.get("content-type", "")
    assert content_type.startswith("text/event-stream")


def test_upload_sse_validation_error_returns_400():
    """POST /api/upload with Accept: text/event-stream and invalid file returns HTTP 400, not SSE."""
    from backend.main import app
    
    client = TestClient(app)
    
    # Invalid file type - should return 400 before SSE starts
    response = client.post(
        "/api/upload",
        files={"file": ("test.txt", b"fake-text-data", "text/plain")},
        headers={"Accept": "text/event-stream"}
    )
    
    assert response.status_code == 400
    assert response.headers.get("content-type") != "text/event-stream"
    # Should have JSON error body
    assert "detail" in response.json()


def test_upload_sse_empty_file_returns_400():
    """POST /api/upload with Accept: text/event-stream and empty file returns HTTP 400."""
    from backend.main import app
    
    client = TestClient(app)
    
    response = client.post(
        "/api/upload",
        files={"file": ("", b"", "")},
        headers={"Accept": "text/event-stream"}
    )
    
    assert response.status_code in [400, 422]
    assert response.headers.get("content-type") != "text/event-stream"
