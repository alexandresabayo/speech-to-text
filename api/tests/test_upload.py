"""Tests for API upload endpoint."""

from fastapi.testclient import TestClient


def test_upload_accepts_audio_file_returns_job_id():
    """POST /api/upload accepts audio file and returns job_id."""
    from api.main import app
    
    client = TestClient(app)
    response = client.post(
        "/api/upload",
        files={"file": ("test.wav", b"fake-wav-data", "audio/wav")}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "job_id" in data
    assert isinstance(data["job_id"], str)
    assert len(data["job_id"]) > 0


def test_get_job_result_returns_mock_transcript():
    """GET /api/jobs/:id/result returns mock Transcript with hardcoded segments."""
    from api.main import app
    
    client = TestClient(app)
    # First create a job via upload
    upload_response = client.post(
        "/api/upload",
        files={"file": ("test.wav", b"fake-wav-data", "audio/wav")}
    )
    job_id = upload_response.json()["job_id"]
    
    # Then get the result
    response = client.get(f"/api/jobs/{job_id}/result")
    
    assert response.status_code == 200
    data = response.json()
    assert "segments" in data
    assert isinstance(data["segments"], list)
    # Mock transcript has hardcoded segments
    assert len(data["segments"]) > 0
    # Each segment has required fields
    segment = data["segments"][0]
    assert "start" in segment
    assert "end" in segment
    assert "text" in segment
    assert "speaker" in segment


def test_upload_rejects_non_audio_file():
    """POST /api/upload rejects non-audio files with 400."""
    from api.main import app
    
    client = TestClient(app)
    response = client.post(
        "/api/upload",
        files={"file": ("test.txt", b"fake-text-data", "text/plain")}
    )
    
    assert response.status_code == 400


def test_upload_rejects_empty_file():
    """POST /api/upload rejects empty file with error status."""
    from api.main import app
    
    client = TestClient(app)
    response = client.post("/api/upload", files={"file": ("", b"", "")})
    
    assert response.status_code in [400, 422]  # FastAPI returns 422 for missing required field
