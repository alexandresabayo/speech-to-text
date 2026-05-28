"""Tests for API upload endpoint."""

from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock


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
    
    # Mock _process_job to NOT complete the job (keep it pending)
    # Since we mock _process_job, the job will stay in pending state
    with patch("api.main._process_job"), \
         patch("api.main._validate_audio_file", return_value=True):
        # First create a job via upload
        upload_response = client.post(
            "/api/upload",
            files={"file": ("test.wav", b"fake-wav-data", "audio/wav")}
        )
        job_id = upload_response.json()["job_id"]
        
        # Job is pending (since _process_job was mocked and didn't run), so result should return 400
        response = client.get(f"/api/jobs/{job_id}/result")
        
        assert response.status_code == 400
        # Error message updated for intermediate results support
        assert "No transcript available yet" in response.json()["detail"]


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


# =============================================================================
# SSE Streaming Tests (#016)
# =============================================================================


def test_upload_sse_returns_event_stream_content_type():
    """POST /api/upload with Accept: text/event-stream returns Content-Type: text/event-stream."""
    from api.main import app
    
    client = TestClient(app)
    
    with patch("api.main._validate_audio_file", return_value=True):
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
    from api.main import app
    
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
    from api.main import app
    
    client = TestClient(app)
    
    response = client.post(
        "/api/upload",
        files={"file": ("", b"", "")},
        headers={"Accept": "text/event-stream"}
    )
    
    assert response.status_code in [400, 422]
    assert response.headers.get("content-type") != "text/event-stream"


@patch("soundfile.read")
@patch("api.diarization.diarize")
@patch("api.asr.asr_only")
@patch("api.asr.assemble_paragraphs")
@patch("api.main._validate_audio_file", return_value=True)
def test_upload_sse_emits_step_events(mock_validate, mock_assemble, mock_asr, mock_diarize, mock_sf_read):
    """POST /api/upload with SSE emits step start and complete events for all 3 steps."""
    from api.main import app
    from api.models import Transcript, Segment
    import numpy as np
    
    client = TestClient(app)
    
    # Setup mocks for soundfile.read - return fake audio data
    mock_sf_read.return_value = (np.zeros(44100, dtype=np.float32), 44100)  # 1 second of audio
    
    # Setup mocks for processing
    mock_diarize.return_value = Transcript(segments=[])
    mock_asr.return_value = Transcript(segments=[
        Segment(start=0.0, end=1.0, text="test", speaker="SPEAKER_00")
    ])
    mock_assemble.return_value = []
    
    response = client.post(
        "/api/upload",
        files={"file": ("test.wav", b"fake-wav-data", "audio/wav")},
        headers={"Accept": "text/event-stream"}
    )
    
    assert response.status_code == 200
    
    # Read all events from the stream
    events = []
    import json
    for line in response.iter_lines():
        if line:
            # TestClient returns strings, not bytes
            line_str = line if isinstance(line, str) else line.decode('utf-8')
            if line_str.startswith('data: '):
                json_str = line_str[6:].strip()
                try:
                    events.append(json.loads(json_str))
                except json.JSONDecodeError:
                    pass
    
    # Check we got step events
    step_events = [e for e in events if e.get('type') == 'step']
    assert len(step_events) >= 6  # At least 3 starts + 3 completes
    
    # Check step numbers
    steps = [e['step'] for e in step_events]
    assert 1 in steps
    assert 2 in steps
    assert 3 in steps
    
    # Check for start and complete statuses
    statuses = [e['status'] for e in step_events]
    assert 'start' in statuses
    assert 'complete' in statuses
    
    # Check total is 3
    for event in step_events:
        assert event['total'] == 3
    
    # Check for done event
    done_events = [e for e in events if e.get('type') == 'done']
    assert len(done_events) == 1
    assert 'job_id' in done_events[0]
    assert 'transcript' in done_events[0]


@patch("soundfile.read")
@patch("api.diarization.diarize")
@patch("api.main._validate_audio_file", return_value=True)
def test_upload_sse_multi_speaker_step_labels(mock_validate, mock_diarize, mock_sf_read):
    """POST /api/upload with SSE and multi-speaker emits correct step labels."""
    from api.main import app
    from api.models import Transcript
    import json
    import numpy as np
    
    client = TestClient(app)
    
    # Setup mocks for soundfile.read
    mock_sf_read.return_value = (np.zeros(44100, dtype=np.float32), 44100)
    
    # Setup mocks for multi-speaker (num_speakers=2 from _DEFAULT_JOB_CONFIG)
    mock_diarize.return_value = Transcript(segments=[])
    
    response = client.post(
        "/api/upload",
        files={"file": ("test.wav", b"fake-wav-data", "audio/wav")},
        headers={"Accept": "text/event-stream"}
    )
    
    assert response.status_code == 200
    
    # Read events
    events = []
    for line in response.iter_lines():
        if line:
            # TestClient returns strings, not bytes
            line_str = line if isinstance(line, str) else line.decode('utf-8')
            if line_str.startswith('data: '):
                json_str = line_str[6:].strip()
                try:
                    events.append(json.loads(json_str))
                except json.JSONDecodeError:
                    pass
    
    # Get step start events
    step_starts = [e for e in events if e.get('type') == 'step' and e.get('status') == 'start']
    
    assert len(step_starts) >= 3
    # Check first step label for multi-speaker
    assert step_starts[0]['label'] == "Speaker diarization"


def test_get_step_labels_multi_speaker():
    """_get_step_labels returns correct labels for multi-speaker."""
    from api.main import _get_step_labels
    
    labels = _get_step_labels(2)
    assert labels == ["Speaker diarization", "Transcribing", "Assembling transcript"]


def test_get_step_labels_single_speaker():
    """_get_step_labels returns correct labels for single-speaker."""
    from api.main import _get_step_labels
    
    labels = _get_step_labels(1)
    assert labels == ["Analyzing audio", "Transcribing", "Assembling transcript"]


def test_format_sse_event():
    """_format_sse_event formats event as SSE data line."""
    from api.main import _format_sse_event
    import json
    
    event = {"type": "step", "status": "start", "step": 1, "total": 3, "label": "Test"}
    result = _format_sse_event(event)
    
    assert result.startswith("data: ")
    assert result.endswith("\n\n")
    # Extract JSON part
    json_part = result[6:-2]  # Remove "data: " and "\n\n"
    assert json.loads(json_part) == event
