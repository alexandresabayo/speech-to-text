"""Tests for Job system and ASR endpoints."""

from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch


def test_upload_creates_job_with_pending_status():
    """POST /api/upload creates a Job with pending status and returns job_id."""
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
    
    # Verify _process_job was called
    assert mock_process.called
    
    # Verify job exists with pending status (since _process_job was mocked)
    job_id = data["job_id"]
    status_response = client.get(f"/api/jobs/{job_id}/status")
    assert status_response.status_code == 200
    status_data = status_response.json()
    assert "status" in status_data
    assert status_data["status"] == "pending"


def test_get_nonexistent_job_status_returns_404():
    """GET /api/jobs/{id}/status returns 404 for nonexistent job."""
    from api.main import app
    
    client = TestClient(app)
    response = client.get("/api/jobs/nonexistent-job-id/status")
    assert response.status_code == 404


def test_get_job_result_returns_404_when_not_found():
    """GET /api/jobs/{id}/result returns 404 for nonexistent job."""
    from api.main import app
    
    client = TestClient(app)
    response = client.get("/api/jobs/nonexistent-job-id/result")
    assert response.status_code == 404


def test_get_job_result_returns_400_when_job_not_completed():
    """GET /api/jobs/{id}/result returns 400 when job is not completed."""
    from api.main import app
    
    client = TestClient(app)
    
    # Create a job with pending status (mock _process_job and _validate_audio_file)
    with patch("api.main._process_job"), \
         patch("api.main._validate_audio_file", return_value=True):
        upload_response = client.post(
            "/api/upload",
            files={"file": ("test.wav", b"fake-wav-data", "audio/wav")}
        )
        job_id = upload_response.json()["job_id"]
    
    # Job is still pending since _process_job was mocked
    response = client.get(f"/api/jobs/{job_id}/result")
    assert response.status_code == 400
    # Error message updated for intermediate results support
    assert "No transcript available yet" in response.json()["detail"]


def test_job_completes_with_transcript():
    """Job transitions from pending to completed with transcript containing SPEAKER_00."""
    from api.main import app
    from api.models import Segment, Transcript
    
    client = TestClient(app)
    
    # Create a job
    with patch("api.main._process_job"), \
         patch("api.main._validate_audio_file", return_value=True):
        upload_response = client.post(
            "/api/upload",
            files={"file": ("test.wav", b"fake-wav-data", "audio/wav")}
        )
        job_id = upload_response.json()["job_id"]
    
    # Mock the transcribe function to return a Transcript model
    mock_transcript = Transcript(
        segments=[
            Segment(start=0.0, end=1.0, text="Hello world", speaker="SPEAKER_00")
        ]
    )
    
    with patch("api.asr.transcribe") as mock_transcribe:
        mock_transcribe.return_value = mock_transcript
        
        # Manually process the job (simulating background processing)
        from api.main import _process_job
        _process_job(job_id, "data/audio/test_short.wav")
    
    # Check status is completed
    status_response = client.get(f"/api/jobs/{job_id}/status")
    assert status_response.status_code == 200
    assert status_response.json()["status"] == "completed"
    
    # Get result - should be serialized Transcript
    result_response = client.get(f"/api/jobs/{job_id}/result")
    assert result_response.status_code == 200
    result = result_response.json()
    assert "segments" in result
    assert len(result["segments"]) > 0
    assert result["segments"][0]["speaker"] == "SPEAKER_00"
