"""Tests for MetadataCollector module."""

from pathlib import Path

from api.metadata_collector import MetadataCollector


class TestMetadataCollector:
    """Test MetadataCollector behavior through public interface."""

    def test_collects_all_fields(self):
        """All metadata fields are populated from input parameters."""
        collector = MetadataCollector()
        audio_path = "/path/to/audio.wav"
        config = {"asr_model": "openai/whisper-large-v3", "language": "en", "num_speakers": 2}
        processing_stats = {"duration": 120.5, "processing_time": 30.25, "gpu": {"device_name": "RTX 4090", "peak_vram_gb": 8.5}}
        
        result = collector.collect(audio_path, config, processing_stats)
        
        assert result["filename"] == "audio.wav"
        assert result["model"] == "openai/whisper-large-v3"
        assert result["duration"] == 120.5
        assert result["processing_time"] == 30.25
        assert result["gpu"]["device_name"] == "RTX 4090"
        assert result["gpu"]["peak_vram_gb"] == 8.5

    def test_extracts_filename_from_path(self):
        """Filename is extracted from audio path."""
        collector = MetadataCollector()
        result = collector.collect("/some/path/to/meeting.wav", {}, {})
        
        assert result["filename"] == "meeting.wav"

    def test_handles_path_object(self):
        """Accepts Path object for audio_path."""
        collector = MetadataCollector()
        result = collector.collect(Path("/path/to/audio.wav"), {}, {})
        
        assert result["filename"] == "audio.wav"

    def test_handles_missing_duration(self):
        """Duration defaults to 0 if not provided."""
        collector = MetadataCollector()
        result = collector.collect("audio.wav", {}, {})
        
        assert result["duration"] == 0

    def test_handles_missing_processing_time(self):
        """Processing time defaults to 0 if not provided."""
        collector = MetadataCollector()
        result = collector.collect("audio.wav", {}, {})
        
        assert result["processing_time"] == 0

    def test_handles_null_gpu_info(self):
        """GPU fields are None when not provided."""
        collector = MetadataCollector()
        result = collector.collect("audio.wav", {}, {})
        
        assert result["gpu"]["device_name"] is None
        assert result["gpu"]["peak_vram_gb"] is None

    def test_handles_partial_gpu_info(self):
        """Partial GPU info is handled gracefully."""
        collector = MetadataCollector()
        processing_stats = {"gpu": {"device_name": "CPU", "peak_vram_gb": None}}
        result = collector.collect("audio.wav", {}, processing_stats)
        
        assert result["gpu"]["device_name"] == "CPU"
        assert result["gpu"]["peak_vram_gb"] is None

    def test_preserves_model_from_config(self):
        """Model is taken from config's asr_model field."""
        collector = MetadataCollector()
        config = {"asr_model": "my-custom-model"}
        result = collector.collect("audio.wav", config, {})
        
        assert result["model"] == "my-custom-model"

    def test_full_metadata_structure(self):
        """Returns complete metadata structure."""
        collector = MetadataCollector()
        audio_path = "test.wav"
        config = {"asr_model": "model-v1", "language": "en", "num_speakers": 2}
        processing_stats = {
            "duration": 60.0,
            "processing_time": 15.0,
            "gpu": {"device_name": "GPU Name", "peak_vram_gb": 5.0}
        }
        
        result = collector.collect(audio_path, config, processing_stats)
        
        # Check all expected keys
        assert "filename" in result
        assert "model" in result
        assert "duration" in result
        assert "processing_time" in result
        assert "gpu" in result
        assert "device_name" in result["gpu"]
        assert "peak_vram_gb" in result["gpu"]
