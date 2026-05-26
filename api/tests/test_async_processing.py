"""Tests for async job processing in upload endpoint."""

import time
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock


def test_upload_returns_immediately_with_pending_status():
    """Upload returns job_id immediately with status='pending' while job processes in background."""
    from api.main import app
    from api.models import JobStatus
    import threading
    
    client = TestClient(app)
    
    # Track if background processing started
    processing_started = []
    
    # Mock _process_job to take a long time (simulate ASR processing)
    def slow_process_job(job_id, audio_path):
        processing_started.append(True)
        time.sleep(2)  # Simulate long-running ASR
        # Update job status to completed via JobRepository
        from api.main import _job_repository
        from api.models import JobId
        job = _job_repository.get(JobId(job_id))
        if job:
            job.status = JobStatus.COMPLETED
            job.transcript = MagicMock()  # Mock transcript
            _job_repository.update(job)
    
    # Mock validate to avoid real file validation
    with patch("api.main._process_job", side_effect=slow_process_job), \
         patch("api.main._validate_audio_file", return_value=True):
        
        # Upload should return immediately, not wait for _process_job
        start_time = time.time()
        response = client.post(
            "/api/upload",
            files={"file": ("test.wav", b"fake-wav-data", "audio/wav")}
        )
        upload_time = time.time() - start_time
        
        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        job_id = data["job_id"]
        
        # Upload should return quickly (< 1 second), not wait for 2s sleep
        assert upload_time < 1.0, f"Upload took {upload_time}s, expected < 1s"
        
        # Job should exist with status='pending' initially
        status_response = client.get(f"/api/jobs/{job_id}/status")
        assert status_response.status_code == 200
        assert status_response.json()["status"] == "pending"
        
        # Background processing should have started (give it a moment to start the thread)
        time.sleep(0.1)
        assert len(processing_started) > 0, "Background processing did not start"


def test_upload_job_processes_in_background():
    """Job processes in background after upload returns."""
    from api.main import app
    from api.models import JobStatus, Segment, Transcript
    import threading
    
    client = TestClient(app)
    
    # Track when processing starts and completes
    processing_started = False
    processing_completed = False
    
    def track_process_job(job_id, audio_path):
        nonlocal processing_started, processing_completed
        processing_started = True
        # Simulate processing
        time.sleep(0.1)
        from api.main import _job_repository
        from api.models import JobId
        job = _job_repository.get(JobId(job_id))
        if job:
            job.status = JobStatus.COMPLETED
            job.transcript = Transcript(segments=[Segment(start=0.0, end=1.0, text="test", speaker="SPEAKER_00")])
            _job_repository.update(job)
        processing_completed = True
    
    with patch("api.main._process_job", side_effect=track_process_job), \
         patch("api.main._validate_audio_file", return_value=True):
        
        response = client.post(
            "/api/upload",
            files={"file": ("test.wav", b"fake-wav-data", "audio/wav")}
        )
        
        assert response.status_code == 200
        job_id = response.json()["job_id"]
        
        # Processing should have started
        assert processing_started, "Background processing did not start"
        
        # Wait for processing to complete
        for _ in range(10):
            if processing_completed:
                break
            time.sleep(0.1)
        
        assert processing_completed, "Background processing did not complete"
        
        # Job should now be completed
        status_response = client.get(f"/api/jobs/{job_id}/status")
        assert status_response.status_code == 200
        assert status_response.json()["status"] == "completed"
        
        result_response = client.get(f"/api/jobs/{job_id}/result")
        assert result_response.status_code == 200
        assert "segments" in result_response.json()
