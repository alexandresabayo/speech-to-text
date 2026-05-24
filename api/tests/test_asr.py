"""Tests for ASR module."""

import os
import pytest
from unittest.mock import MagicMock, patch


def test_transcribe_with_mock_pipeline():
    """transcribe function accepts mock pipeline and returns transcript with SPEAKER_00."""
    from api.asr import transcribe
    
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
    
    # Mock audio loading
    with patch("api.asr.load_audio") as mock_load:
        mock_load.return_value = (b"fake-audio-data", 16000)
        
        result = transcribe("/fake/path.wav", pipeline=mock_pipeline)
    
    assert result is not None
    assert "segments" in result
    assert len(result["segments"]) > 0
    segment = result["segments"][0]
    assert "speaker" in segment
    assert segment["speaker"] == "SPEAKER_00"
    assert "text" in segment
    assert "start" in segment
    assert "end" in segment


def test_transcribe_uses_default_pipeline_when_none_provided():
    """transcribe function uses default pipeline when pipeline=None."""
    from api.asr import transcribe
    
    with patch("api.asr.build_pipeline") as mock_build, \
         patch("api.asr.load_audio") as mock_load:
        mock_pipeline = MagicMock()
        mock_pipeline.return_value = {
            "text": "Test",
            "chunks": [{"text": "Test", "timestamp": (0.0, 1.0)}]
        }
        mock_build.return_value = mock_pipeline
        mock_load.return_value = (b"fake-audio", 16000)
        
        result = transcribe("/fake/path.wav", pipeline=None)
    
    mock_build.assert_called_once()
    assert result is not None


def test_build_pipeline_exists():
    """build_pipeline function exists and is callable."""
    from api import asr
    assert hasattr(asr, "build_pipeline")
    assert callable(asr.build_pipeline)


@pytest.mark.integration
def test_integration_transcribe_real_audio_on_gpu():
    """Integration test: transcribe real audio file with real pipeline on GPU."""
    import torch
    from api.asr import transcribe
    
    # Ensure GPU is available
    assert torch.cuda.is_available(), "GPU must be available for integration test"
    
    # Transcribe the test audio file
    audio_path = "data/audio/test_short.wav"
    result = transcribe(audio_path)
    
    # Verify result structure
    assert "segments" in result
    assert len(result["segments"]) > 0
    
    # Verify each segment has required fields
    for segment in result["segments"]:
        assert "start" in segment
        assert "end" in segment
        assert "text" in segment
        assert "speaker" in segment
        assert segment["speaker"] == "SPEAKER_00"
        # Verify timestamps are reasonable
        assert segment["start"] >= 0
        assert segment["end"] >= segment["start"]
        # Verify text is not empty
        assert len(segment["text"]) > 0
