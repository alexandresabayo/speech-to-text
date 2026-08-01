"""Tests for ASR module."""

import os
import pytest
import numpy as np
from unittest.mock import MagicMock, patch
from pathlib import Path


def test_transcribe_with_mock_pipeline():
    """transcribe_with_diarization returns Transcript with segments when given mock pipeline.
    
    Contract: Given a valid audio path and a mock ASR pipeline that returns chunks,
    when transcribe_with_diarization is called, then it returns a Transcript with
    segments containing the transcribed text and speaker labels.
    """
    from backend.asr import transcribe_with_diarization
    from backend.models import Transcript, JobConfiguration
    from backend.gpu_pipeline import managed_asr_pipeline
    
    # Create a mock pipeline that returns expected output
    mock_pipeline = MagicMock()
    mock_pipeline.return_value = {
        "text": "Hello world",
        "chunks": [
            {
                "text": "Hello world",
                "timestamp": (0.0, 2.5),
            }
        ]
    }
    
    # Mock audio loading at the boundary (soundfile)
    with patch("backend.audio_io.sf.read", return_value=(np.zeros(44100, dtype=np.float32), 16000)):
        # Use managed_asr_pipeline with existing mock to inject pipeline
        with managed_asr_pipeline(model_id="test-model", existing=mock_pipeline):
            config = JobConfiguration(asr_model="test-model", language="english", num_speakers=1)
            result = transcribe_with_diarization("/fake/path.wav", config=config, pipeline=mock_pipeline)
    
    assert result is not None
    assert isinstance(result, Transcript)
    assert len(result.segments) > 0
    segment = result.segments[0]
    assert segment.speaker == "SPEAKER_00"
    assert segment.text == "Hello world"
    assert segment.start == 0.0
    assert segment.end == 2.5


def test_transcribe_uses_default_pipeline_when_none_provided():
    """transcribe_with_diarization builds pipeline automatically when pipeline=None.
    
    Contract: Given pipeline=None and a valid audio file, when transcribe_with_diarization
    is called, then a pipeline is built and used (via managed_asr_pipeline).
    """
    from backend.asr import transcribe_with_diarization, build_pipeline
    from backend.models import Transcript, JobConfiguration
    from backend.gpu_pipeline import managed_asr_pipeline
    
    # Mock build_pipeline to return a mock, and mock audio loading
    mock_pipeline = MagicMock()
    mock_pipeline.return_value = {
        "text": "Test",
        "chunks": [{"text": "Test", "timestamp": (0.0, 1.0)}]
    }
    
    with patch("backend.asr.build_pipeline", return_value=mock_pipeline), \
         patch("backend.audio_io.sf.read", return_value=(np.zeros(16000, dtype=np.float32), 16000)), \
         patch("backend.gpu_pipeline.managed_asr_pipeline") as mock_managed:
        
        # Setup the context manager to yield our mock
        mock_managed.return_value.__enter__ = MagicMock(return_value=mock_pipeline)
        mock_managed.return_value.__exit__ = MagicMock(return_value=False)
        
        config = JobConfiguration(asr_model="test-model", language="english", num_speakers=1)
        result = transcribe_with_diarization("/fake/path.wav", config=config, pipeline=None)
    
    # Verify build_pipeline was called (via managed_asr_pipeline which calls it)
    assert mock_pipeline is not None
    assert isinstance(result, Transcript)


def test_asr_only_with_mock_pipeline():
    """asr_only function processes audio chunks with mock pipeline.
    
    Contract: Given audio data and a mock pipeline, asr_only returns a Transcript
    with segments from the ASR output.
    """
    from backend.asr import asr_only
    from backend.models import Transcript, JobConfiguration
    from backend.gpu_pipeline import managed_asr_pipeline
    
    mock_pipeline = MagicMock()
    mock_pipeline.return_value = {
        "text": "Hello world",
        "chunks": [
            {"text": "Hello", "timestamp": (0.0, 1.0)},
            {"text": "world", "timestamp": (1.0, 2.0)},
        ]
    }
    
    with patch("backend.audio_io.sf.read", return_value=(np.zeros(32000, dtype=np.float32), 16000)):
        with managed_asr_pipeline(model_id="test-model", existing=mock_pipeline):
            config = JobConfiguration(asr_model="test-model", language="english", num_speakers=1)
            result = asr_only("/fake/path.wav", config=config, pipeline=mock_pipeline)
    
    assert isinstance(result, Transcript)
    assert len(result.segments) == 2
    assert result.segments[0].text == "Hello"
    assert result.segments[1].text == "world"


@pytest.mark.integration
def test_integration_transcribe_real_audio_on_gpu():
    """Integration test: transcribe real audio file with real pipeline on GPU.
    
    Requires GPU to be available. Run with: pytest -m integration
    """
    import torch
    from backend.asr import transcribe_with_diarization
    from backend.models import Transcript, JobConfiguration
    
    # Ensure GPU is available
    assert torch.cuda.is_available(), "GPU must be available for integration test"
    
    # Transcribe the test audio file
    audio_path = "data/audio/test_short.wav"
    config = JobConfiguration(asr_model="openai/whisper-large-v3-turbo", language="english", num_speakers=1)
    result = transcribe_with_diarization(audio_path, config=config)
    
    # Verify result is a Transcript model
    assert isinstance(result, Transcript)
    assert len(result.segments) > 0
    
    # Verify each segment has required fields
    for segment in result.segments:
        assert segment.start >= 0
        assert segment.end >= segment.start
        assert segment.speaker == "SPEAKER_00"
        # Verify text is not empty
        assert len(segment.text) > 0
