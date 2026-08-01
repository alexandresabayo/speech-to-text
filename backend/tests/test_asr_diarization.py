"""Tests for ASR + Diarization integration."""

import pytest
import numpy as np
from pathlib import Path
from unittest.mock import Mock, patch

from backend.models import Segment, Transcript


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


class TestASRDiarizationIntegration:
    """Tests for ASR + Diarization integration."""

    def test_transcribe_with_diarization_integrates_speaker_labels(self):
        """transcribe_with_diarization() should integrate diarization to assign speaker labels."""
        from backend.asr import transcribe_with_diarization
        
        # Mock diarization to return speaker segments
        mock_annotation = MockAnnotation([
            (MockTurn(0.0, 15.0), None, "SPEAKER_00"),
            (MockTurn(15.0, 30.0), None, "SPEAKER_01"),
        ])
        mock_diar_pipeline = Mock(return_value=mock_annotation)
        
        # Mock ASR pipeline - need to make it return a dict with chunks
        # The pipeline call returns a result dict, not a Mock
        mock_asr_result_dict = {
            "chunks": [
                {"timestamp": (0.0, 5.0), "text": "Hello world"},
                {"timestamp": (5.0, 10.0), "text": "How are you"},
                {"timestamp": (15.0, 20.0), "text": "I am fine"},
                {"timestamp": (20.0, 25.0), "text": "Thank you"},
            ]
        }
        mock_asr_pipeline = Mock(return_value=mock_asr_result_dict)
        
        audio_path = Path("data/audio/test.wav")
        
        with patch("backend.asr.build_pipeline", return_value=mock_asr_pipeline), \
             patch("soundfile.read", return_value=(np.zeros(480000, dtype=np.float32), 16000)), \
             patch("backend.diarization.diarize") as mock_diarize:
            # Mock diarize to return a Transcript directly
            from backend.models import Segment, Transcript
            mock_diarize.return_value = Transcript(segments=[
                Segment(start=0.0, end=15.0, text="", speaker="SPEAKER_00"),
                Segment(start=15.0, end=30.0, text="", speaker="SPEAKER_01"),
            ])
        
            from backend.models import JobConfiguration
            config = JobConfiguration(asr_model="test", language="english", num_speakers=2)
            result = transcribe_with_diarization(audio_path, config=config)
        
        assert isinstance(result, Transcript)
        assert len(result.segments) == 4
        
        # First two chunks should be SPEAKER_00 (0-15s)
        assert result.segments[0].speaker == "SPEAKER_00"
        assert result.segments[1].speaker == "SPEAKER_00"
        
        # Last two chunks should be SPEAKER_01 (15-30s)
        assert result.segments[2].speaker == "SPEAKER_01"
        assert result.segments[3].speaker == "SPEAKER_01"

    def test_transcribe_without_diarization_uses_single_speaker(self):
        """When diarization fails, should fall back to single speaker."""
        from backend.asr import transcribe_with_diarization
        
        # Mock ASR pipeline
        mock_asr_result_dict = {
            "chunks": [
                {"timestamp": (0.0, 5.0), "text": "Hello"},
            ]
        }
        mock_asr_pipeline = Mock(return_value=mock_asr_result_dict)
        
        audio_path = Path("data/audio/test.wav")
        
        with patch("backend.asr.build_pipeline", return_value=mock_asr_pipeline), \
             patch("soundfile.read", return_value=(np.zeros(80000, dtype=np.float32), 16000)), \
             patch("backend.diarization.diarize", side_effect=RuntimeError("GPU not available")):
            
            from backend.models import JobConfiguration
            config = JobConfiguration(asr_model="test", language="english", num_speakers=2)
            result = transcribe_with_diarization(audio_path, config=config)
        
        assert isinstance(result, Transcript)
        assert len(result.segments) == 1
        # Should fall back to single speaker
        assert result.segments[0].speaker == "SPEAKER_00"

    def test_speaker_assignment_by_timestamp(self):
        """ASR chunks should be assigned to speakers based on their timestamps."""
        from backend.asr import transcribe_with_diarization
        
        # Mock ASR pipeline
        mock_asr_result_dict = {
            "chunks": [
                {"timestamp": (2.0, 5.0), "text": "Chunk at 2-5s"},
                {"timestamp": (12.0, 15.0), "text": "Chunk at 12-15s"},
            ]
        }
        mock_asr_pipeline = Mock(return_value=mock_asr_result_dict)
        
        audio_path = Path("data/audio/test.wav")
        
        with patch("backend.asr.build_pipeline", return_value=mock_asr_pipeline), \
             patch("soundfile.read", return_value=(np.zeros(320000, dtype=np.float32), 16000)), \
             patch("backend.diarization.diarize") as mock_diarize:
            from backend.models import Segment, Transcript
            mock_diarize.return_value = Transcript(segments=[
                Segment(start=0.0, end=10.0, text="", speaker="SPEAKER_00"),
                Segment(start=10.0, end=20.0, text="", speaker="SPEAKER_01"),
            ])
        
            from backend.models import JobConfiguration
            config = JobConfiguration(asr_model="test", language="english", num_speakers=2)
            result = transcribe_with_diarization(audio_path, config=config)
        
        assert result.segments[0].speaker == "SPEAKER_00"  # 2-5s falls in 0-10s
        assert result.segments[1].speaker == "SPEAKER_01"  # 12-15s falls in 10-20s

    def test_single_speaker_skips_diarization(self):
        """When num_speakers=1, should skip diarization entirely."""
        from backend.asr import transcribe_with_diarization
        
        # Mock ASR pipeline
        mock_asr_result_dict = {
            "chunks": [
                {"timestamp": (0.0, 5.0), "text": "Hello"},
            ]
        }
        mock_asr_pipeline = Mock(return_value=mock_asr_result_dict)
        
        audio_path = Path("data/audio/test.wav")
        
        with patch("backend.asr.build_pipeline", return_value=mock_asr_pipeline), \
             patch("soundfile.read", return_value=(np.zeros(80000, dtype=np.float32), 16000)), \
             patch("backend.diarization.diarize") as mock_diarize:
            
            from backend.models import JobConfiguration
            config = JobConfiguration(asr_model="test", language="english", num_speakers=1)
            result = transcribe_with_diarization(audio_path, config=config)
            
            # diarize should NOT be called when num_speakers=1
            mock_diarize.assert_not_called()
        
        assert isinstance(result, Transcript)
        assert len(result.segments) == 1
        assert result.segments[0].speaker == "SPEAKER_00"
