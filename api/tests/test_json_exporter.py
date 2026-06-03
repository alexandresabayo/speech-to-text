"""Tests for JsonExporter module."""

import json

import pytest

from api.json_exporter import JsonExporter
from api.models import ExportRequest, Segment, Transcript


class TestJsonExporter:
    """Test JsonExporter behavior through public interface."""

    def test_exports_empty_transcript_as_empty_list(self):
        """Empty transcript produces empty JSON array."""
        exporter = JsonExporter()
        transcript = Transcript(segments=[])
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="json",
            metadata={}
        )
        result = exporter.export(request)
        
        assert result == "[]"

    def test_exports_single_segment(self):
        """Single segment produces JSON array with one Segment object."""
        exporter = JsonExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.5, text="Hello world", speaker="SPEAKER_00")
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="json",
            metadata={}
        )
        result = exporter.export(request)
        
        parsed = json.loads(result)
        assert len(parsed) == 1
        assert parsed[0]["start"] == 0.0
        assert parsed[0]["end"] == 1.5
        assert parsed[0]["text"] == "Hello world"
        assert parsed[0]["speaker"] == "SPEAKER_00"

    def test_exports_multiple_segments_flat_list(self):
        """Multiple segments produce flat list maintaining order."""
        exporter = JsonExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="First", speaker="SPEAKER_00"),
            Segment(start=1.0, end=2.0, text="Second", speaker="SPEAKER_01"),
            Segment(start=2.0, end=3.0, text="Third", speaker="SPEAKER_00"),
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="json",
            metadata={}
        )
        result = exporter.export(request)
        
        parsed = json.loads(result)
        assert len(parsed) == 3
        assert parsed[0]["text"] == "First"
        assert parsed[1]["text"] == "Second"
        assert parsed[2]["text"] == "Third"

    def test_output_uses_raw_speaker_ids_only(self):
        """Speaker IDs are raw (SPEAKER_00) not display names (Alice)."""
        exporter = JsonExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="Hi", speaker="SPEAKER_00"),
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={"SPEAKER_00": "Alice"},
            format="json",
            metadata={}
        )
        result = exporter.export(request)
        
        parsed = json.loads(result)
        assert parsed[0]["speaker"] == "SPEAKER_00"
        assert "Alice" not in result

    def test_output_has_no_metadata_wrapper(self):
        """Output is just the array, no surrounding metadata object."""
        exporter = JsonExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="Test", speaker="SPEAKER_00"),
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="json",
            metadata={}
        )
        result = exporter.export(request)
        
        parsed = json.loads(result)
        # Should be a list, not a dict with metadata keys
        assert isinstance(parsed, list)
        assert "metadata" not in result
        assert "filename" not in result

    def test_output_is_valid_json(self):
        """Output parses as valid JSON."""
        exporter = JsonExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="Valid JSON test", speaker="SPEAKER_00"),
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="json",
            metadata={}
        )
        result = exporter.export(request)
        
        # Should not raise
        parsed = json.loads(result)
        assert isinstance(parsed, list)
