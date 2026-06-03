"""Tests for TextExporter module."""

from api.models import ExportRequest, Segment, Transcript
from api.text_exporter import TextExporter


class TestTextExporter:
    """Test TextExporter behavior through public interface."""

    def test_empty_paragraphs(self):
        """Empty paragraphs produces header, separators, and footer."""
        exporter = TextExporter()
        transcript = Transcript(segments=[])
        metadata = {
            "filename": "test.wav",
            "model": "openai/whisper-large-v3-turbo",
            "duration": 60.0,
            "processing_time": 15.0,
            "gpu": {"device_name": "NVIDIA RTX 4090", "peak_vram_gb": 8.5}
        }
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="txt",
            metadata=metadata
        )
        result = exporter.export(request)
        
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
        transcript = Transcript(segments=[])
        metadata = {
            "filename": "meeting.wav",
            "model": "openai/whisper-large-v3",
            "duration": 120.5,
            "processing_time": 30.25,
            "gpu": {"device_name": "Test GPU", "peak_vram_gb": 5.0}
        }
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="txt",
            metadata=metadata
        )
        result = exporter.export(request)
        
        assert "Transcription: meeting.wav" in result
        assert "Model        : openai/whisper-large-v3" in result
        assert "Duration     :" in result
        assert "Generated in :" in result

    def test_separator_lines_present(self):
        """Separator lines (70 equals) appear before and after transcript."""
        exporter = TextExporter()
        transcript = Transcript(segments=[])
        metadata = {
            "filename": "test.wav",
            "model": "test-model",
            "duration": 10.0,
            "processing_time": 2.0,
            "gpu": {"device_name": None, "peak_vram_gb": None}
        }
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="txt",
            metadata=metadata
        )
        result = exporter.export(request)
        
        separator = "=" * 70
        assert separator in result
        # Should appear twice: before and after transcript
        assert result.count(separator) == 2

    def test_transcript_content_included(self):
        """Transcript content appears between separators."""
        exporter = TextExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
            Segment(start=1.0, end=2.0, text="World", speaker="SPEAKER_01"),
        ])
        metadata = {
            "filename": "test.wav",
            "model": "test-model",
            "duration": 10.0,
            "processing_time": 2.0,
            "gpu": {"device_name": None, "peak_vram_gb": None}
        }
        request = ExportRequest(
            transcript=transcript,
            display_names={"SPEAKER_00": "Alice", "SPEAKER_01": "Bob"},
            format="txt",
            metadata=metadata
        )
        result = exporter.export(request)
        
        assert "Alice: Hello" in result
        assert "Bob: World" in result

    def test_footer_format(self):
        """Footer includes peak VRAM information."""
        exporter = TextExporter()
        transcript = Transcript(segments=[])
        metadata = {
            "filename": "test.wav",
            "model": "test-model",
            "duration": 10.0,
            "processing_time": 2.0,
            "gpu": {"device_name": "GPU", "peak_vram_gb": 10.5}
        }
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="txt",
            metadata=metadata
        )
        result = exporter.export(request)
        
        assert "Peak VRAM:" in result
        assert "10.5" in result

    def test_handles_null_gpu_info(self):
        """Handles null GPU info gracefully."""
        exporter = TextExporter()
        transcript = Transcript(segments=[])
        metadata = {
            "filename": "test.wav",
            "model": "test-model",
            "duration": 10.0,
            "processing_time": 2.0,
            "gpu": {"device_name": None, "peak_vram_gb": None}
        }
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="txt",
            metadata=metadata
        )
        result = exporter.export(request)
        
        # Should still produce valid output
        assert "Transcription: test.wav" in result
        assert "Peak VRAM:" in result

    def test_processing_time_calculation(self):
        """Processing time is displayed in the header."""
        exporter = TextExporter()
        transcript = Transcript(segments=[])
        metadata = {
            "filename": "test.wav",
            "model": "test-model",
            "duration": 60.0,
            "processing_time": 30.0,
            "gpu": {"device_name": None, "peak_vram_gb": None}
        }
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="txt",
            metadata=metadata
        )
        result = exporter.export(request)
        
        assert "Generated in :" in result

    def test_complete_format(self):
        """Complete text export matches expected structure."""
        exporter = TextExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
            Segment(start=1.0, end=2.0, text="World", speaker="SPEAKER_01"),
        ])
        metadata = {
            "filename": "meeting.wav",
            "model": "openai/whisper-large-v3",
            "duration": 180.0,
            "processing_time": 45.0,
            "gpu": {"device_name": "NVIDIA RTX 4090", "peak_vram_gb": 12.0}
        }
        request = ExportRequest(
            transcript=transcript,
            display_names={"SPEAKER_00": "Speaker 1", "SPEAKER_01": "Speaker 2"},
            format="txt",
            metadata=metadata
        )
        result = exporter.export(request)
        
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
