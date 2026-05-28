"""Tests for TextExporter module."""

from api.text_exporter import TextExporter


class TestTextExporter:
    """Test TextExporter behavior through public interface."""

    def test_empty_paragraphs(self):
        """Empty paragraphs produces header, separators, and footer."""
        exporter = TextExporter()
        metadata = {
            "filename": "test.wav",
            "model": "openai/whisper-large-v3-turbo",
            "duration": 60.0,
            "processing_time": 15.0,
            "gpu": {"device_name": "NVIDIA RTX 4090", "peak_vram_gb": 8.5}
        }
        result = exporter.export("", metadata)
        
        assert "test.wav" in result
        assert "openai/whisper-large-v3-turbo" in result
        assert "60.0" in result or "60" in result  # duration
        assert "15.0" in result or "15" in result  # processing time
        assert "=" * 70 in result
        assert "Peak VRAM" in result
        assert "8.5" in result

    def test_header_format(self):
        """Header includes all metadata fields."""
        exporter = TextExporter()
        metadata = {
            "filename": "meeting.wav",
            "model": "openai/whisper-large-v3",
            "duration": 120.5,
            "processing_time": 30.25,
            "gpu": {"device_name": "Test GPU", "peak_vram_gb": 5.0}
        }
        result = exporter.export("Some text", metadata)
        
        assert "Transcription: meeting.wav" in result
        assert "Model        : openai/whisper-large-v3" in result
        assert "Duration     :" in result
        assert "Generated in :" in result

    def test_separator_lines_present(self):
        """Separator lines (70 equals) appear before and after transcript."""
        exporter = TextExporter()
        metadata = {
            "filename": "test.wav",
            "model": "test-model",
            "duration": 10.0,
            "processing_time": 2.0,
            "gpu": {"device_name": None, "peak_vram_gb": None}
        }
        result = exporter.export("Transcript content", metadata)
        
        separator = "=" * 70
        assert separator in result
        # Should appear twice: before and after transcript
        assert result.count(separator) == 2

    def test_transcript_content_included(self):
        """Transcript content appears between separators."""
        exporter = TextExporter()
        metadata = {
            "filename": "test.wav",
            "model": "test-model",
            "duration": 10.0,
            "processing_time": 2.0,
            "gpu": {"device_name": None, "peak_vram_gb": None}
        }
        paragraphs = "Alice: Hello\nBob: World"
        result = exporter.export(paragraphs, metadata)
        
        assert "Alice: Hello" in result
        assert "Bob: World" in result

    def test_footer_format(self):
        """Footer includes peak VRAM information."""
        exporter = TextExporter()
        metadata = {
            "filename": "test.wav",
            "model": "test-model",
            "duration": 10.0,
            "processing_time": 2.0,
            "gpu": {"device_name": "GPU", "peak_vram_gb": 10.5}
        }
        result = exporter.export("", metadata)
        
        assert "Peak VRAM:" in result
        assert "10.5" in result

    def test_handles_null_gpu_info(self):
        """Handles null GPU info gracefully."""
        exporter = TextExporter()
        metadata = {
            "filename": "test.wav",
            "model": "test-model",
            "duration": 10.0,
            "processing_time": 2.0,
            "gpu": {"device_name": None, "peak_vram_gb": None}
        }
        result = exporter.export("", metadata)
        
        # Should still produce valid output
        assert "Transcription: test.wav" in result
        assert "Peak VRAM:" in result

    def test_processing_time_calculation(self):
        """Processing time is displayed in the header."""
        exporter = TextExporter()
        metadata = {
            "filename": "test.wav",
            "model": "test-model",
            "duration": 60.0,
            "processing_time": 30.0,
            "gpu": {"device_name": None, "peak_vram_gb": None}
        }
        result = exporter.export("", metadata)
        
        assert "Generated in :" in result

    def test_complete_format(self):
        """Complete text export matches expected structure."""
        exporter = TextExporter()
        metadata = {
            "filename": "meeting.wav",
            "model": "openai/whisper-large-v3",
            "duration": 180.0,
            "processing_time": 45.0,
            "gpu": {"device_name": "NVIDIA RTX 4090", "peak_vram_gb": 12.0}
        }
        paragraphs = "Speaker 1: Hello\nSpeaker 2: World"
        result = exporter.export(paragraphs, metadata)
        
        # Verify structure
        lines = result.split("\n")
        # Header lines
        assert any("Transcription: meeting.wav" in line for line in lines)
        assert any("Model" in line and "openai/whisper-large-v3" in line for line in lines)
        assert any("Duration" in line for line in lines)
        assert any("Generated in" in line for line in lines)
        # Separator
        assert any("=" * 70 in line for line in lines)
        # Content
        assert any("Speaker 1: Hello" in line for line in lines)
        # Footer
        assert any("Peak VRAM:" in line for line in lines)
