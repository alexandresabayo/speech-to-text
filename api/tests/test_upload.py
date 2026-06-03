"""Tests for API upload endpoint."""

from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock


def test_upload_sse_returns_event_stream():
    """POST /api/upload returns SSE event stream."""
    from api.main import app
    
    client = TestClient(app)
    
    # Mock _validate_audio_file to avoid real file validation
    with patch("api.main._validate_audio_file", return_value=True):
        response = client.post(
            "/api/upload",
            files={"file": ("test.wav", b"fake-wav-data", "audio/wav")}
        )
    
    assert response.status_code == 200
    content_type = response.headers.get("content-type", "")
    assert content_type.startswith("text/event-stream")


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


@patch("soundfile.SoundFile")
@patch("soundfile.read")
@patch("api.asr.build_pipeline")
@patch("api.diarization.diarize")
@patch("api.asr.asr_only")
@patch("api.asr.assemble_paragraphs")
@patch("api.main._validate_audio_file", return_value=True)
def test_upload_sse_emits_step_events(mock_validate, mock_assemble, mock_asr, mock_diarize, mock_build, mock_sf_read, mock_sf_soundfile):
    """POST /api/upload with SSE emits step start and complete events for all 3 steps."""
    from api.main import app
    from api.models import Transcript, Segment
    import numpy as np
    
    client = TestClient(app)
    
    # Setup mocks for soundfile.read - return fake audio data
    mock_sf_read.return_value = (np.zeros(44100, dtype=np.float32), 44100)  # 1 second of audio
    
    # Setup mock for SoundFile context manager (used by audio_duration)
    mock_sf_instance = MagicMock()
    mock_sf_instance.frames = 44100
    mock_sf_instance.samplerate = 44100
    mock_sf_soundfile.return_value.__enter__.return_value = mock_sf_instance
    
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
    
    # Check total is 3 for start events
    step_start_events = [e for e in step_events if e.get('status') == 'start']
    for event in step_start_events:
        assert event['total'] == 3
    
    # Check for done event
    done_events = [e for e in events if e.get('type') == 'done']
    assert len(done_events) == 1
    assert 'job_id' in done_events[0]
    assert 'transcript' in done_events[0]
    assert 'paragraphs' in done_events[0]


@patch("soundfile.SoundFile")
@patch("soundfile.read")
@patch("api.asr.build_pipeline")
@patch("api.diarization.diarize")
@patch("api.asr.asr_only")
@patch("api.asr.assemble_paragraphs")
@patch("api.main._validate_audio_file", return_value=True)
def test_upload_sse_done_event_includes_metadata(mock_validate, mock_assemble, mock_asr, mock_diarize, mock_build, mock_sf_read, mock_sf_soundfile):
    """POST /api/upload with SSE done event includes metadata object with all required fields."""
    from api.main import app
    from api.models import Transcript, Segment
    import numpy as np
    import json
    
    client = TestClient(app)
    
    # Setup mocks for soundfile.read - return fake audio data (1 second)
    mock_sf_read.return_value = (np.zeros(44100, dtype=np.float32), 44100)
    
    # Setup mock for SoundFile context manager (used by audio_duration)
    mock_sf_instance = MagicMock()
    mock_sf_instance.frames = 44100
    mock_sf_instance.samplerate = 44100
    mock_sf_soundfile.return_value.__enter__.return_value = mock_sf_instance
    
    # Setup mocks for processing
    mock_diarize.return_value = Transcript(segments=[])
    mock_asr.return_value = Transcript(segments=[
        Segment(start=0.0, end=1.0, text="test", speaker="SPEAKER_00")
    ])
    mock_assemble.return_value = []
    
    response = client.post(
        "/api/upload",
        files={"file": ("meeting.wav", b"fake-wav-data", "audio/wav")},
        headers={"Accept": "text/event-stream"}
    )
    
    assert response.status_code == 200
    
    # Read all events from the stream
    events = []
    for line in response.iter_lines():
        if line:
            line_str = line if isinstance(line, str) else line.decode('utf-8')
            if line_str.startswith('data: '):
                json_str = line_str[6:].strip()
                try:
                    events.append(json.loads(json_str))
                except json.JSONDecodeError:
                    pass
    
    # Check for done event
    done_events = [e for e in events if e.get('type') == 'done']
    assert len(done_events) == 1
    done_event = done_events[0]
    
    # Check metadata is present
    assert 'metadata' in done_event
    metadata = done_event['metadata']
    
    # Check all required metadata fields
    assert 'filename' in metadata
    assert metadata['filename'] == "meeting.wav"
    
    assert 'model' in metadata
    assert metadata['model'] == "openai/whisper-large-v3-turbo"
    
    assert 'duration' in metadata
    assert isinstance(metadata['duration'], float)
    assert metadata['duration'] > 0
    
    assert 'processing_time' in metadata
    assert isinstance(metadata['processing_time'], float)
    assert metadata['processing_time'] >= 0
    
    assert 'gpu' in metadata
    assert 'device_name' in metadata['gpu']
    assert 'peak_vram_gb' in metadata['gpu']
    
    # GPU fields should be null when CUDA is not available (in test environment)
    # or populated when available
    assert metadata['gpu']['device_name'] is None or isinstance(metadata['gpu']['device_name'], str)
    assert metadata['gpu']['peak_vram_gb'] is None or isinstance(metadata['gpu']['peak_vram_gb'], float)


@patch("soundfile.SoundFile")
@patch("soundfile.read")
@patch("api.asr.build_pipeline")
@patch("api.diarization.diarize")
@patch("api.asr.asr_only")
@patch("api.asr.assemble_paragraphs")
@patch("api.main._validate_audio_file", return_value=True)
def test_upload_sse_multi_speaker_step_labels(mock_validate, mock_assemble, mock_asr, mock_diarize, mock_build, mock_sf_read, mock_sf_soundfile):
    """POST /api/upload with SSE and multi-speaker emits correct step labels."""
    from api.main import app
    from api.models import Transcript, Segment
    import json
    import numpy as np
    
    client = TestClient(app)
    
    # Setup mocks for soundfile.read
    mock_sf_read.return_value = (np.zeros(44100, dtype=np.float32), 44100)
    
    # Setup mock for SoundFile context manager (used by audio_duration)
    mock_sf_instance = MagicMock()
    mock_sf_instance.frames = 44100
    mock_sf_instance.samplerate = 44100
    mock_sf_soundfile.return_value.__enter__.return_value = mock_sf_instance
    
    # Setup mocks for multi-speaker (num_speakers=2 from defaults)
    mock_diarize.return_value = Transcript(segments=[])
    mock_asr.return_value = Transcript(segments=[
        Segment(start=0.0, end=1.0, text="test", speaker="SPEAKER_00")
    ])
    mock_assemble.return_value = []
    
    response = client.post(
        "/api/upload",
        files={"file": ("test.wav", b"fake-wav-data", "audio/wav")},
        data={"num_speakers": 2},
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
    assert step_starts[0]['label'] == "Speaker detection"


def test_get_step_labels_multi_speaker():
    """_step_labels returns correct labels for multi-speaker."""
    from api.pipeline import _step_labels
    
    labels = _step_labels(2)
    assert labels == ["Speaker detection", "Transcribing", "Assembling transcript"]


def test_get_step_labels_single_speaker():
    """_step_labels returns correct labels for single-speaker."""
    from api.pipeline import _step_labels
    
    labels = _step_labels(1)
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


# =============================================================================
# Chunk Progress Events Tests (#017)
# =============================================================================


@patch("soundfile.SoundFile")
@patch("soundfile.read")
@patch("api.asr.build_pipeline")
@patch("api.diarization.diarize")
@patch("api.asr.asr_only")
@patch("api.asr.assemble_paragraphs")
@patch("api.main._validate_audio_file", return_value=True)
def test_upload_sse_emits_chunk_events(mock_validate, mock_assemble, mock_asr, mock_diarize, mock_build, mock_sf_read, mock_sf_soundfile):
    """POST /api/upload with SSE emits chunk events with current, total, elapsed, duration."""
    from api.main import app
    from api.models import Transcript, Segment
    import numpy as np
    import json
    
    client = TestClient(app)
    
    # Setup mocks for soundfile.read - return 90 seconds of audio (3 chunks at 30s each)
    # 44100 samples/sec * 90 sec = 3,969,000 samples
    mock_sf_read.return_value = (np.zeros(44100 * 90, dtype=np.float32), 44100)
    
    # Setup mock for SoundFile context manager (used by audio_duration)
    mock_sf_instance = MagicMock()
    mock_sf_instance.frames = 44100 * 90
    mock_sf_instance.samplerate = 44100
    mock_sf_soundfile.return_value.__enter__.return_value = mock_sf_instance
    
    # Setup mocks for processing
    mock_diarize.return_value = Transcript(segments=[])
    
    # Mock asr_only to call the chunk callback
    def mock_asr_only(*args, **kwargs):
        # Get the chunk_callback from kwargs
        chunk_callback = kwargs.get('chunk_callback')
        if chunk_callback:
            # Simulate 3 chunks of 30 seconds each
            for i in range(3):
                chunk_callback(i, 3, i * 30.0, 90.0)
        return Transcript(segments=[Segment(start=0.0, end=1.0, text="test", speaker="SPEAKER_00")])
    
    mock_asr.side_effect = mock_asr_only
    mock_assemble.return_value = []
    
    response = client.post(
        "/api/upload",
        files={"file": ("test.wav", b"fake-wav-data", "audio/wav")},
        headers={"Accept": "text/event-stream"}
    )
    
    assert response.status_code == 200
    
    # Read all events from the stream
    events = []
    for line in response.iter_lines():
        if line:
            line_str = line if isinstance(line, str) else line.decode('utf-8')
            if line_str.startswith('data: '):
                json_str = line_str[6:].strip()
                try:
                    events.append(json.loads(json_str))
                except json.JSONDecodeError:
                    pass
    
    # Check we got chunk events
    chunk_events = [e for e in events if e.get('type') == 'chunk']
    assert len(chunk_events) == 3
    
    # Check first chunk event
    assert chunk_events[0]['current'] == 0
    assert chunk_events[0]['total'] == 3
    assert chunk_events[0]['elapsed'] == 0.0
    assert chunk_events[0]['duration'] == 90.0
    
    # Check second chunk event
    assert chunk_events[1]['current'] == 1
    assert chunk_events[1]['total'] == 3
    assert chunk_events[1]['elapsed'] == 30.0
    
    # Check third chunk event
    assert chunk_events[2]['current'] == 2
    assert chunk_events[2]['total'] == 3
    assert chunk_events[2]['elapsed'] == 60.0


@patch("soundfile.SoundFile")
@patch("soundfile.read")
@patch("api.asr.build_pipeline")
@patch("api.diarization.diarize")
@patch("api.asr.assemble_paragraphs")
@patch("api.main._validate_audio_file", return_value=True)
def test_upload_sse_chunk_failure_emits_error_with_partial(mock_validate, mock_assemble, mock_diarize, mock_build, mock_sf_read, mock_sf_soundfile):
    """POST /api/upload with SSE emits error with partial_transcript on chunk failure."""
    from api.main import app
    from api.models import Transcript, Segment
    from api.asr import ChunkProcessingError
    
    # Setup mock for SoundFile context manager (used by audio_duration)
    mock_sf_instance = MagicMock()
    mock_sf_instance.frames = 44100 * 60
    mock_sf_instance.samplerate = 44100
    mock_sf_soundfile.return_value.__enter__.return_value = mock_sf_instance
    import numpy as np
    import json
    
    client = TestClient(app)
    
    # Setup mocks for soundfile.read - return 60 seconds of audio (2 chunks)
    mock_sf_read.return_value = (np.zeros(44100 * 60, dtype=np.float32), 44100)
    
    # Setup mocks for processing
    mock_diarize.return_value = Transcript(segments=[])
    mock_assemble.return_value = []
    
    # Mock asr_only to raise ChunkProcessingError after first chunk
    def mock_asr_only(*args, **kwargs):
        chunk_callback = kwargs.get('chunk_callback')
        if chunk_callback:
            # Emit first chunk event
            chunk_callback(0, 2, 0.0, 60.0)
        # Raise error after first chunk
        partial = Transcript(segments=[Segment(start=0.0, end=1.0, text="partial", speaker="SPEAKER_00")])
        raise ChunkProcessingError("Chunk 1 failed", partial)
    
    from unittest.mock import patch
    with patch("api.asr.asr_only", side_effect=mock_asr_only):
        response = client.post(
            "/api/upload",
            files={"file": ("test.wav", b"fake-wav-data", "audio/wav")},
            headers={"Accept": "text/event-stream"}
        )
        
        assert response.status_code == 200
        
        # Read all events from the stream
        events = []
        for line in response.iter_lines():
            if line:
                line_str = line if isinstance(line, str) else line.decode('utf-8')
                if line_str.startswith('data: '):
                    json_str = line_str[6:].strip()
                    try:
                        events.append(json.loads(json_str))
                    except json.JSONDecodeError:
                        pass
        
        # Check we got a chunk event
        chunk_events = [e for e in events if e.get('type') == 'chunk']
        assert len(chunk_events) == 1
        assert chunk_events[0]['current'] == 0
        
        # Check we got an error event with partial_transcript and job_id
        error_events = [e for e in events if e.get('type') == 'error']
        assert len(error_events) == 1
        assert 'job_id' in error_events[0]
        assert 'partial_transcript' in error_events[0]
        assert error_events[0]['partial_transcript'] is not None
