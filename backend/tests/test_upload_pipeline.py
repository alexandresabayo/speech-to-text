"""Pipeline tests for transcription - Testing TranscriptionPipeline directly.

These tests verify pipeline behavior without mocking internal functions.
Mock only at module boundaries: backend.audio_io, backend.diarization, backend.asr, backend.paragraph_assembler

This file was split from test_upload.py to separate HTTP endpoint tests from
pipeline unit tests, enabling better decoupling (Issue #016, #017).
"""

import tempfile
import numpy as np
from pathlib import Path
from unittest.mock import patch

from backend.pipeline import TranscriptionPipeline, PipelineJob, RecordingProgressReporter
from backend.models import JobConfiguration, Transcript, Segment


# =============================================================================
# Pipeline Tests - Testing TranscriptionPipeline directly
# =============================================================================


def test_pipeline_emits_step_events():
    """TranscriptionPipeline emits step start and complete events for all 3 steps."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name
    
    try:
        # Mock audio loading at boundary
        with patch("backend.audio_io.sf.read", return_value=(np.zeros(44100, dtype=np.float32), 44100)):
            with patch("backend.audio_io.audio_duration", return_value=1.0):
                with patch("backend.diarization.diarize", return_value=Transcript(segments=[])):
                    with patch("backend.asr.asr_only", return_value=Transcript(segments=[
                        Segment(start=0.0, end=1.0, text="test", speaker="SPEAKER_00")
                    ])):
                        with patch("backend.paragraph_assembler.assemble_paragraphs", return_value=[]):
                            with patch("backend.metadata_collector.MetadataCollector") as mock_metadata:
                                mock_metadata.return_value.collect.return_value = {
                                    "filename": "test.wav",
                                    "model": "test-model",
                                    "duration": 1.0,
                                    "processing_time": 0.1,
                                    "gpu": {"device_name": None, "peak_vram_gb": None}
                                }
                                
                                job = PipelineJob(
                                    job_id="test-job-001",
                                    audio_path=Path(tmp_path),
                                    config=JobConfiguration(asr_model="test-model", language="english", num_speakers=2),
                                    original_filename="test.wav"
                                )
                                
                                reporter = RecordingProgressReporter()
                                pipeline = TranscriptionPipeline()
                                pipeline.run(job, reporter)
                                
                                # Check step events were recorded
                                step_start_events = [e for e in reporter.events if e.get('type') == 'step_start']
                                step_complete_events = [e for e in reporter.events if e.get('type') == 'step_complete']
                                
                                assert len(step_start_events) == 3
                                assert len(step_complete_events) == 3
                                
                                # Check step numbers
                                steps_started = [e['step'] for e in step_start_events]
                                assert 1 in steps_started
                                assert 2 in steps_started
                                assert 3 in steps_started
                                
                                # Check total is 3 for all start events
                                for event in step_start_events:
                                    assert event['total'] == 3
                                
                                # Check done was called
                                assert reporter.done_called
                                assert reporter.final_transcript is not None
    finally:
        Path(tmp_path).unlink()


def test_pipeline_done_event_includes_metadata():
    """TranscriptionPipeline done event includes metadata with all required fields."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name
    
    try:
        with patch("backend.audio_io.sf.read", return_value=(np.zeros(44100, dtype=np.float32), 44100)):
            with patch("backend.audio_io.audio_duration", return_value=1.0):
                with patch("backend.diarization.diarize", return_value=Transcript(segments=[])):
                    with patch("backend.asr.asr_only", return_value=Transcript(segments=[
                        Segment(start=0.0, end=1.0, text="test", speaker="SPEAKER_00")
                    ])):
                        with patch("backend.paragraph_assembler.assemble_paragraphs", return_value=[]):
                            with patch("backend.metadata_collector.MetadataCollector") as mock_metadata:
                                mock_metadata.return_value.collect.return_value = {
                                    "filename": "meeting.wav",
                                    "model": "openai/whisper-large-v3-turbo",
                                    "duration": 1.0,
                                    "processing_time": 0.1,
                                    "gpu": {"device_name": None, "peak_vram_gb": None}
                                }
                                
                                job = PipelineJob(
                                    job_id="test-job-002",
                                    audio_path=Path(tmp_path),
                                    config=JobConfiguration(
                                        asr_model="openai/whisper-large-v3-turbo",
                                        language="english",
                                        num_speakers=2
                                    ),
                                    original_filename="meeting.wav"
                                )
                                
                                reporter = RecordingProgressReporter()
                                pipeline = TranscriptionPipeline()
                                pipeline.run(job, reporter)
                                
                                assert reporter.done_called
                                metadata = reporter.final_metadata
                                
                                assert metadata['filename'] == "meeting.wav"
                                assert metadata['model'] == "openai/whisper-large-v3-turbo"
                                assert isinstance(metadata['duration'], float)
                                assert metadata['duration'] > 0
                                assert isinstance(metadata['processing_time'], float)
                                assert metadata['processing_time'] >= 0
                                assert 'gpu' in metadata
    finally:
        Path(tmp_path).unlink()


def test_pipeline_multi_speaker_step_labels():
    """TranscriptionPipeline with multi-speaker uses correct step labels."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name
    
    try:
        with patch("backend.audio_io.sf.read", return_value=(np.zeros(44100, dtype=np.float32), 44100)):
            with patch("backend.audio_io.audio_duration", return_value=1.0):
                with patch("backend.diarization.diarize", return_value=Transcript(segments=[])):
                    with patch("backend.asr.asr_only", return_value=Transcript(segments=[
                        Segment(start=0.0, end=1.0, text="test", speaker="SPEAKER_00")
                    ])):
                        with patch("backend.paragraph_assembler.assemble_paragraphs", return_value=[]):
                            with patch("backend.metadata_collector.MetadataCollector") as mock_metadata:
                                mock_metadata.return_value.collect.return_value = {
                                    "filename": "test.wav",
                                    "model": "test-model",
                                    "duration": 1.0,
                                    "processing_time": 0.1,
                                    "gpu": {"device_name": None, "peak_vram_gb": None}
                                }
                                
                                job = PipelineJob(
                                    job_id="test-job-003",
                                    audio_path=Path(tmp_path),
                                    config=JobConfiguration(asr_model="test-model", language="english", num_speakers=2),
                                    original_filename="test.wav"
                                )
                                
                                reporter = RecordingProgressReporter()
                                pipeline = TranscriptionPipeline()
                                pipeline.run(job, reporter)
                                
                                # Check first step label for multi-speaker
                                step_starts = [e for e in reporter.events if e.get('type') == 'step_start']
                                assert len(step_starts) >= 1
                                assert step_starts[0]['label'] == "Speaker detection"
    finally:
        Path(tmp_path).unlink()


def test_pipeline_emits_chunk_events():
    """TranscriptionPipeline emits chunk events with current, total, elapsed, duration."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name
    
    try:
        # Mock 90 seconds of audio (3 chunks at 30s each)
        with patch("backend.audio_io.sf.read", return_value=(np.zeros(44100 * 90, dtype=np.float32), 44100)):
            with patch("backend.audio_io.audio_duration", return_value=90.0):
                
                # Mock asr_only to call the chunk callback
                def mock_asr_only(*args, **kwargs):
                    chunk_callback = kwargs.get('chunk_callback')
                    if chunk_callback:
                        # Simulate 3 chunks of 30 seconds each
                        for i in range(3):
                            chunk_callback(i, 3, i * 30.0, 90.0)
                    return Transcript(segments=[Segment(start=0.0, end=1.0, text="test", speaker="SPEAKER_00")])
                
                with patch("backend.diarization.diarize", return_value=Transcript(segments=[])):
                    with patch("backend.asr.asr_only", side_effect=mock_asr_only):
                        with patch("backend.paragraph_assembler.assemble_paragraphs", return_value=[]):
                            with patch("backend.metadata_collector.MetadataCollector") as mock_metadata:
                                mock_metadata.return_value.collect.return_value = {
                                    "filename": "test.wav",
                                    "model": "test-model",
                                    "duration": 90.0,
                                    "processing_time": 0.1,
                                    "gpu": {"device_name": None, "peak_vram_gb": None}
                                }
                                
                                job = PipelineJob(
                                    job_id="test-job-004",
                                    audio_path=Path(tmp_path),
                                    config=JobConfiguration(asr_model="test-model", language="english", num_speakers=1),
                                    original_filename="test.wav"
                                )
                                
                                reporter = RecordingProgressReporter()
                                pipeline = TranscriptionPipeline()
                                pipeline.run(job, reporter)
                                
                                # Check we got chunk events
                                chunk_events = [e for e in reporter.events if e.get('type') == 'chunk']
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
    finally:
        Path(tmp_path).unlink()


def test_pipeline_chunk_failure_emits_error_with_partial():
    """TranscriptionPipeline emits error with partial_transcript on chunk failure."""
    from backend.asr import ChunkProcessingError
    
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name
    
    try:
        with patch("backend.audio_io.sf.read", return_value=(np.zeros(44100 * 60, dtype=np.float32), 44100)):
            with patch("backend.audio_io.audio_duration", return_value=60.0):
                with patch("backend.diarization.diarize", return_value=Transcript(segments=[])):
                    
                    # Mock asr_only to raise ChunkProcessingError after first chunk
                    def mock_asr_only(*args, **kwargs):
                        chunk_callback = kwargs.get('chunk_callback')
                        if chunk_callback:
                            # Emit first chunk event
                            chunk_callback(0, 2, 0.0, 60.0)
                        # Raise error after first chunk
                        partial = Transcript(segments=[Segment(start=0.0, end=1.0, text="partial", speaker="SPEAKER_00")])
                        raise ChunkProcessingError("Chunk 1 failed", partial)
                    
                    with patch("backend.asr.asr_only", side_effect=mock_asr_only):
                        with patch("backend.paragraph_assembler.assemble_paragraphs", return_value=[]):
                            job = PipelineJob(
                                job_id="test-job-005",
                                audio_path=Path(tmp_path),
                                config=JobConfiguration(asr_model="test-model", language="english", num_speakers=1),
                                original_filename="test.wav"
                            )
                            
                            reporter = RecordingProgressReporter()
                            pipeline = TranscriptionPipeline()
                            pipeline.run(job, reporter)
                            
                            # Check we got a chunk event
                            chunk_events = [e for e in reporter.events if e.get('type') == 'chunk']
                            assert len(chunk_events) == 1
                            assert chunk_events[0]['current'] == 0
                            
                            # Check we got an error event with partial_transcript
                            assert reporter.error_called
                            assert reporter.partial_transcript is not None
                            assert len(reporter.partial_transcript.segments) == 1
                            assert reporter.partial_transcript.segments[0].text == "partial"
    finally:
        Path(tmp_path).unlink()
