"""Tests for TranscriptExporter module."""

import pytest

from api.models import ExportRequest, Segment, Transcript
from api.transcript_exporter import TranscriptExporter


class TestTranscriptExporter:
    """Test TranscriptExporter behavior through public interface."""

    def test_delegates_to_json_exporter(self):
        """JSON format delegates to JsonExporter."""
        exporter = TranscriptExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="Test", speaker="SPEAKER_00")
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="json",
            metadata={"filename": "test.wav", "model": "test"}
        )
        
        result = exporter.export(request)
        
        # Should be valid JSON array
        import json
        parsed = json.loads(result)
        assert isinstance(parsed, list)
        assert len(parsed) == 1

    def test_delegates_to_text_exporter(self):
        """TXT format delegates to TextExporter."""
        exporter = TranscriptExporter()
        transcript = Transcript(segments=[])
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="txt",
            metadata={"filename": "test.wav", "model": "test", "duration": 10.0, "processing_time": 2.0, "gpu": {"device_name": None, "peak_vram_gb": None}}
        )
        
        result = exporter.export(request)
        
        # Should contain text export format
        assert "Transcription: test.wav" in result
        assert "=" * 70 in result

    def test_delegates_to_srt_exporter(self):
        """SRT format delegates to SrtExporter."""
        exporter = TranscriptExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="Test", speaker="SPEAKER_00")
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={"SPEAKER_00": "Alice"},
            format="srt",
            metadata={}
        )
        
        result = exporter.export(request)
        
        # Should contain SRT format
        assert "1" in result
        assert "00:00:00,000 --> 00:00:01,000" in result
        assert "Alice: Test" in result

    def test_raises_error_for_unknown_format(self):
        """Unknown format raises ValueError."""
        exporter = TranscriptExporter()
        request = ExportRequest(
            transcript=Transcript(segments=[]),
            display_names={},
            format="unknown",
            metadata={}
        )
        
        with pytest.raises(ValueError, match="Unknown export format"):
            exporter.export(request)

    def test_case_insensitive_format(self):
        """Format parameter is case-insensitive."""
        exporter = TranscriptExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="Test", speaker="SPEAKER_00")
        ])
        metadata = {"filename": "test.wav", "model": "test", "duration": 10.0, "processing_time": 2.0, "gpu": {"device_name": None, "peak_vram_gb": None}}
        
        # Should work with uppercase
        request_upper = ExportRequest(
            transcript=transcript,
            display_names={},
            format="JSON",
            metadata=metadata
        )
        request_lower = ExportRequest(
            transcript=transcript,
            display_names={},
            format="json",
            metadata=metadata
        )
        
        result_upper = exporter.export(request_upper)
        result_lower = exporter.export(request_lower)
        
        assert result_upper == result_lower

    def test_passes_correct_parameters_to_exporters(self):
        """Correct parameters are passed to sub-exporters."""
        exporter = TranscriptExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
            Segment(start=1.0, end=2.0, text="World", speaker="SPEAKER_01"),
        ])
        metadata = {"filename": "test.wav", "model": "test", "duration": 10.0, "processing_time": 2.0, "gpu": {"device_name": None, "peak_vram_gb": None}}
        display_names = {"SPEAKER_00": "Alice", "SPEAKER_01": "Bob"}
        
        # Test SRT with display names
        request_srt = ExportRequest(
            transcript=transcript,
            display_names=display_names,
            format="srt",
            metadata=metadata
        )
        result_srt = exporter.export(request_srt)
        assert "Alice: Hello" in result_srt
        assert "Bob: World" in result_srt
        
        # Test JSON ignores display names (uses raw IDs)
        import json
        request_json = ExportRequest(
            transcript=transcript,
            display_names=display_names,
            format="json",
            metadata=metadata
        )
        result_json = exporter.export(request_json)
        parsed = json.loads(result_json)
        assert parsed[0]["speaker"] == "SPEAKER_00"
        assert parsed[1]["speaker"] == "SPEAKER_01"

    def test_empty_transcript_handling(self):
        """Handles empty transcript gracefully."""
        exporter = TranscriptExporter()
        transcript = Transcript(segments=[])
        metadata = {"filename": "test.wav", "model": "test", "duration": 0, "processing_time": 0, "gpu": {"device_name": None, "peak_vram_gb": None}}
        
        # JSON should produce empty array
        import json
        request_json = ExportRequest(
            transcript=transcript,
            display_names={},
            format="json",
            metadata=metadata
        )
        result_json = exporter.export(request_json)
        assert json.loads(result_json) == []
        
        # SRT should produce empty string
        request_srt = ExportRequest(
            transcript=transcript,
            display_names={},
            format="srt",
            metadata=metadata
        )
        result_srt = exporter.export(request_srt)
        assert result_srt == ""
        
        # TXT should still produce header and footer
        request_txt = ExportRequest(
            transcript=transcript,
            display_names={},
            format="txt",
            metadata=metadata
        )
        result_txt = exporter.export(request_txt)
        assert "Transcription: test.wav" in result_txt
