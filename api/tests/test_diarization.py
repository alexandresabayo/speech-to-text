"""Tests for speaker diarization module."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from api.models import Segment, Transcript


class MockTurn:
    """Mock pyannote turn object."""
    def __init__(self, start, end):
        self.start = start
        self.end = end


class MockAnnotation:
    """Mock pyannote annotation object."""
    def __init__(self, tracks):
        self._tracks = tracks
    
    def itertracks(self, yield_label=True):
        for turn, _, speaker in self._tracks:
            yield turn, None, speaker


class TestDiarization:
    """Tests for diarization module functionality."""

    def test_diarize_returns_transcript_with_segments(self):
        """Diarization should return a Transcript with segments and speaker labels."""
        from api.diarization import diarize
        
        # Create mock pipeline and diarization output
        mock_annotation = MockAnnotation([
            (MockTurn(0.0, 2.5), None, "SPEAKER_00"),
            (MockTurn(2.5, 5.0), None, "SPEAKER_01"),
        ])
        mock_pipeline = Mock(return_value=mock_annotation)
        
        audio_path = Path("data/audio/test_multi_speaker.wav")
        
        with patch("api.diarization.build_diarization_pipeline", return_value=mock_pipeline), \
             patch("api.diarization.load_audio", return_value=(np.array([], dtype=np.float32), 16000)):
            result = diarize(audio_path, num_speakers=2)
        
        assert isinstance(result, Transcript)
        assert len(result.segments) == 2
        
        # Each segment should have a speaker label
        for segment in result.segments:
            assert isinstance(segment, Segment)
            assert segment.speaker.startswith("SPEAKER_")
            assert segment.start >= 0
            assert segment.end > segment.start

    def test_diarize_multiple_speakers(self):
        """Diarization should detect multiple speakers in audio."""
        from api.diarization import diarize
        
        mock_annotation = MockAnnotation([
            (MockTurn(0.0, 2.0), None, "SPEAKER_00"),
            (MockTurn(2.0, 4.0), None, "SPEAKER_01"),
            (MockTurn(4.0, 6.0), None, "SPEAKER_00"),
        ])
        mock_pipeline = Mock(return_value=mock_annotation)
        
        audio_path = Path("data/audio/test_multi_speaker.wav")
        
        with patch("api.diarization.build_diarization_pipeline", return_value=mock_pipeline), \
             patch("api.diarization.load_audio", return_value=(np.array([], dtype=np.float32), 16000)):
            result = diarize(audio_path, num_speakers=2)
        
        # Should have segments from multiple speakers
        speakers = set(segment.speaker for segment in result.segments)
        assert len(speakers) == 2  # Exactly 2 different speakers
        assert "SPEAKER_00" in speakers
        assert "SPEAKER_01" in speakers
        
        # Verify speaker labels follow expected pattern
        for speaker in speakers:
            assert speaker.startswith("SPEAKER_")

    def test_diarize_single_speaker(self):
        """Diarization should work with single speaker audio."""
        from api.diarization import diarize
        
        mock_annotation = MockAnnotation([
            (MockTurn(0.0, 3.0), None, "SPEAKER_00"),
            (MockTurn(3.0, 6.0), None, "SPEAKER_00"),
        ])
        mock_pipeline = Mock(return_value=mock_annotation)
        
        audio_path = Path("data/audio/test_single_speaker.wav")
        
        with patch("api.diarization.build_diarization_pipeline", return_value=mock_pipeline), \
             patch("api.diarization.load_audio", return_value=(np.array([], dtype=np.float32), 16000)):
            result = diarize(audio_path, num_speakers=1)
        
        # All segments should be from the same speaker
        speakers = set(segment.speaker for segment in result.segments)
        assert len(speakers) == 1
        assert list(speakers)[0] == "SPEAKER_00"

    def test_diarize_uses_provided_pipeline(self):
        """Diarization should use provided pipeline instead of creating new one."""
        from api.diarization import diarize
        
        mock_annotation = MockAnnotation([
            (MockTurn(0.0, 2.0), None, "SPEAKER_00"),
        ])
        mock_pipeline = Mock(return_value=mock_annotation)
        
        audio_path = Path("data/audio/test.wav")
        
        # Call with provided pipeline
        with patch("api.diarization.build_diarization_pipeline") as mock_build, \
             patch("api.diarization.load_audio", return_value=(np.array([], dtype=np.float32), 16000)):
            result = diarize(audio_path, num_speakers=2, pipeline=mock_pipeline)
            
            # build_diarization_pipeline should NOT be called
            mock_build.assert_not_called()
        
        assert isinstance(result, Transcript)
        assert len(result.segments) == 1

    def test_diarize_cleans_up_pipeline_when_created(self):
        """Diarization should clean up pipeline when it created it."""
        from api.diarization import diarize
        import gc
        import torch
        
        mock_annotation = MockAnnotation([
            (MockTurn(0.0, 2.0), None, "SPEAKER_00"),
        ])
        mock_pipeline = Mock(return_value=mock_annotation)
        
        audio_path = Path("data/audio/test.wav")
        
        # Mock gc.collect and torch.cuda.empty_cache
        with patch("api.diarization.build_diarization_pipeline", return_value=mock_pipeline) as mock_build, \
             patch("api.diarization.load_audio", return_value=(np.array([], dtype=np.float32), 16000)), \
             patch("api.diarization.gc.collect") as mock_gc, \
             patch("api.diarization.torch.cuda.empty_cache") as mock_cache:
            
            result = diarize(audio_path, num_speakers=2)
            
            # build_diarization_pipeline should be called
            mock_build.assert_called_once()
            
            # Cleanup should be called
            mock_gc.assert_called_once()
            mock_cache.assert_called_once()

    def test_build_pipeline_requires_gpu(self):
        """build_diarization_pipeline should require GPU."""
        from api.diarization import build_diarization_pipeline
        
        # Need to mock both pyannote import and GPU check
        # First mock pyannote so it doesn't fail on import
        with patch.dict("sys.modules", {"pyannote.audio": Mock(), "pyannote": Mock()}), \
             patch("api.diarization.torch.cuda.is_available", return_value=False):
            with pytest.raises(RuntimeError, match="GPU/CUDA is required"):
                build_diarization_pipeline()

    def test_extract_segments_with_diarize_output(self):
        """Test segment extraction from pyannote DiarizeOutput (3.1+)."""
        from api.diarization import _extract_diarization_segments
        
        mock_annotation = MockAnnotation([
            (MockTurn(0.0, 2.0), None, "SPEAKER_00"),
            (MockTurn(2.0, 4.0), None, "SPEAKER_01"),
        ])
        
        # Mock DiarizeOutput with speaker_diarization attribute
        mock_output = Mock()
        mock_output.speaker_diarization = mock_annotation
        
        segments = _extract_diarization_segments(mock_output)
        
        assert len(segments) == 2
        assert segments[0] == (0.0, 2.0, "SPEAKER_00")
        assert segments[1] == (2.0, 4.0, "SPEAKER_01")

    def test_extract_segments_with_bare_annotation(self):
        """Test segment extraction from bare Annotation (older pyannote)."""
        from api.diarization import _extract_diarization_segments
        
        mock_annotation = MockAnnotation([
            (MockTurn(0.0, 2.0), None, "SPEAKER_00"),
        ])
        
        # Bare annotation (no wrapper)
        segments = _extract_diarization_segments(mock_annotation)
        
        assert len(segments) == 1
        assert segments[0] == (0.0, 2.0, "SPEAKER_00")


# Need numpy for audio array mocking
import numpy as np
