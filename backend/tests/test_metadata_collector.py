"""Tests for MetadataCollector module."""

from pathlib import Path
from unittest.mock import patch

from backend.metadata_collector import MetadataCollector


class TestMetadataCollector:
    """Test MetadataCollector behavior through public interface."""

    def test_collects_all_fields(self):
        """All metadata fields are populated from input parameters."""
        collector = MetadataCollector()
        
        # Mock GPU probing to avoid CUDA dependency
        with patch.object(collector, '_probe_gpu', return_value=("RTX 4090", 8.5)):
            result = collector.collect(
                original_filename="audio.wav",
                asr_model="openai/whisper-large-v3",
                duration_s=120.5,
                processing_time=30.25,
            )
        
        assert result["filename"] == "audio.wav"
        assert result["model"] == "openai/whisper-large-v3"
        assert result["duration"] == 120.5
        assert result["processing_time"] == 30.25
        assert result["gpu"]["device_name"] == "RTX 4090"
        assert result["gpu"]["peak_vram_gb"] == 8.5

    def test_extracts_filename_from_path(self):
        """Filename is extracted from original_filename parameter."""
        collector = MetadataCollector()
        
        with patch.object(collector, '_probe_gpu', return_value=(None, None)):
            result = collector.collect(
                original_filename="meeting.wav",
                asr_model="test-model",
                duration_s=0.0,
                processing_time=0.0,
            )
        
        assert result["filename"] == "meeting.wav"

    def test_handles_missing_duration(self):
        """Duration is used as-is from parameter."""
        collector = MetadataCollector()
        
        with patch.object(collector, '_probe_gpu', return_value=(None, None)):
            result = collector.collect(
                original_filename="audio.wav",
                asr_model="test",
                duration_s=0.0,
                processing_time=0.0,
            )
        
        assert result["duration"] == 0.0

    def test_handles_missing_processing_time(self):
        """Processing time is used as-is from parameter."""
        collector = MetadataCollector()
        
        with patch.object(collector, '_probe_gpu', return_value=(None, None)):
            result = collector.collect(
                original_filename="audio.wav",
                asr_model="test",
                duration_s=0.0,
                processing_time=0.0,
            )
        
        assert result["processing_time"] == 0.0

    def test_handles_null_gpu_info(self):
        """GPU fields are None when CUDA is not available."""
        collector = MetadataCollector()
        
        with patch.object(collector, '_probe_gpu', return_value=(None, None)):
            result = collector.collect(
                original_filename="audio.wav",
                asr_model="test",
                duration_s=0.0,
                processing_time=0.0,
            )
        
        assert result["gpu"]["device_name"] is None
        assert result["gpu"]["peak_vram_gb"] is None

    def test_handles_partial_gpu_info_from_probe(self):
        """GPU probe can return partial information."""
        collector = MetadataCollector()
        
        with patch.object(collector, '_probe_gpu', return_value=("CPU", None)):
            result = collector.collect(
                original_filename="audio.wav",
                asr_model="test",
                duration_s=10.0,
                processing_time=5.0,
            )
        
        assert result["gpu"]["device_name"] == "CPU"
        assert result["gpu"]["peak_vram_gb"] is None

    def test_preserves_model_from_asr_model(self):
        """Model is taken from asr_model parameter."""
        collector = MetadataCollector()
        
        with patch.object(collector, '_probe_gpu', return_value=(None, None)):
            result = collector.collect(
                original_filename="audio.wav",
                asr_model="my-custom-model",
                duration_s=0.0,
                processing_time=0.0,
            )
        
        assert result["model"] == "my-custom-model"

    def test_full_metadata_structure(self):
        """Returns complete metadata structure with all required keys."""
        collector = MetadataCollector()
        
        with patch.object(collector, '_probe_gpu', return_value=("GPU Name", 5.0)):
            result = collector.collect(
                original_filename="test.wav",
                asr_model="model-v1",
                duration_s=60.0,
                processing_time=15.0,
            )
        
        # Check all expected keys
        assert "filename" in result
        assert "model" in result
        assert "duration" in result
        assert "processing_time" in result
        assert "gpu" in result
        assert "device_name" in result["gpu"]
        assert "peak_vram_gb" in result["gpu"]
        
        # Verify rounding
        assert result["duration"] == 60.0
        assert result["processing_time"] == 15.0

    def test_duration_and_processing_time_are_rounded(self):
        """Duration and processing_time are rounded to 2 decimal places."""
        collector = MetadataCollector()
        
        with patch.object(collector, '_probe_gpu', return_value=(None, None)):
            result = collector.collect(
                original_filename="test.wav",
                asr_model="test",
                duration_s=123.4567,
                processing_time=78.9012,
            )
        
        assert result["duration"] == 123.46
        assert result["processing_time"] == 78.90
