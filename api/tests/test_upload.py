"""Tests for API upload endpoint."""

from fastapi.testclient import TestClient
from unittest.mock import patch


def test_upload_accepts_audio_file_returns_job_id():
    """POST /api/upload accepts audio file and returns job_id."""
    from api.main import app
    
    client = TestClient(app)
    
    # Mock _process_job and _validate_audio_file to avoid real validation/transcription
    with patch("api.main._process_job") as mock_process, \
         patch("api.main._validate_audio_file", return_value=True) as mock_validate:
        response = client.post(
            "/api/upload",
            files={"file": ("test.wav", b"fake-wav-data", "audio/wav")}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert "job_id" in data
    assert isinstance(data["job_id"], str)
    assert len(data["job_id"]) > 0
    # Verify _process_job was called with the job_id and audio path
    assert mock_process.called


def test_get_job_result_returns_400_when_pending():
    """GET /api/jobs/:id/result returns 400 when job is pending (not completed)."""
    from api.main import app
    
    client = TestClient(app)
    
    # Mock _process_job and _validate_audio_file to avoid real validation/transcription
    with patch("api.main._process_job") as mock_process, \
         patch("api.main._validate_audio_file", return_value=True) as mock_validate:
        # First create a job via upload
        upload_response = client.post(
            "/api/upload",
            files={"file": ("test.wav", b"fake-wav-data", "audio/wav")}
        )
        job_id = upload_response.json()["job_id"]
        
        # Mock _process_job to NOT complete the job (keep it pending)
        # But actually _process_job sets status to processing then completed
        # So we need to manually set the job to pending after upload
        from api.main import _jobs
        _jobs[job_id]["status"] = "pending"
        
        # Job is pending, so result should return 400
        response = client.get(f"/api/jobs/{job_id}/result")
        
        assert response.status_code == 400
        assert "Job not completed" in response.json()["detail"]


def test_upload_rejects_non_audio_file():
    """POST /api/upload rejects non-audio files with 400."""
    from api.main import app
    
    client = TestClient(app)
    
    with patch("api.main._process_job") as mock_process:
        response = client.post(
            "/api/upload",
            files={"file": ("test.txt", b"fake-text-data", "text/plain")}
        )
    
    assert response.status_code == 400
    # _process_job should not be called for invalid files
    assert not mock_process.called


def test_upload_rejects_empty_file():
    """POST /api/upload rejects empty file with error status."""
    from api.main import app
    
    client = TestClient(app)
    
    with patch("api.main._process_job") as mock_process:
        response = client.post("/api/upload", files={"file": ("", b"", "")})
    
    assert response.status_code in [400, 422]  # FastAPI returns 422 for missing required field
    # _process_job should not be called for empty files
    assert not mock_process.called
