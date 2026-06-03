"""Tests for SrtExporter module."""

from api.models import ExportRequest, Segment, Transcript
from api.srt_exporter import SrtExporter


class TestSrtExporter:
    """Test SrtExporter behavior through public interface."""

    def test_exports_empty_segments(self):
        """Empty segments list produces empty string."""
        exporter = SrtExporter()
        transcript = Transcript(segments=[])
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="srt",
            metadata={}
        )
        result = exporter.export(request)
        assert result == ""

    def test_single_segment_format(self):
        """Single segment produces correctly formatted SRT entry."""
        exporter = SrtExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.5, text="Hello world", speaker="SPEAKER_00")
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={"SPEAKER_00": "Alice"},
            format="srt",
            metadata={}
        )
        result = exporter.export(request)
        
        lines = result.strip().split("\n")
        assert lines[0] == "1"
        assert "00:00:00,000 --> 00:00:01,500" in result
        assert "Alice: Hello world" in result

    def test_sequential_numbering(self):
        """Entries are numbered sequentially starting at 1."""
        exporter = SrtExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="First", speaker="SPEAKER_00"),
            Segment(start=1.0, end=2.0, text="Second", speaker="SPEAKER_01"),
            Segment(start=2.0, end=3.0, text="Third", speaker="SPEAKER_00"),
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={"SPEAKER_00": "Alice", "SPEAKER_01": "Bob"},
            format="srt",
            metadata={}
        )
        result = exporter.export(request)
        
        assert "1" in result  # First entry
        assert "2" in result  # Second entry
        assert "3" in result  # Third entry

    def test_timestamp_format(self):
        """Timestamps formatted as HH:MM:SS,mmm --> HH:MM:SS,mmm."""
        exporter = SrtExporter()
        transcript = Transcript(segments=[
            Segment(start=123.456, end=789.012, text="Test", speaker="SPEAKER_00")
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={"SPEAKER_00": "Alice"},
            format="srt",
            metadata={}
        )
        result = exporter.export(request)
        
        # 123.456 seconds = 00:02:03,456
        # 789.012 seconds = 00:13:09,012
        assert "00:02:03,456 --> 00:13:09,012" in result

    def test_speaker_prefix_with_display_name(self):
        """Text is prefixed with display name and colon."""
        exporter = SrtExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={"SPEAKER_00": "Alice"},
            format="srt",
            metadata={}
        )
        result = exporter.export(request)
        
        assert "Alice: Hello" in result

    def test_uses_raw_speaker_id_when_no_display_name(self):
        """Falls back to raw speaker ID when no display name mapping."""
        exporter = SrtExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={},
            format="srt",
            metadata={}
        )
        result = exporter.export(request)
        
        assert "SPEAKER_00: Hello" in result

    def test_blank_line_between_entries(self):
        """Blank line separates SRT entries."""
        exporter = SrtExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=1.0, text="First", speaker="SPEAKER_00"),
            Segment(start=1.0, end=2.0, text="Second", speaker="SPEAKER_01"),
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={"SPEAKER_00": "Alice", "SPEAKER_01": "Bob"},
            format="srt",
            metadata={}
        )
        result = exporter.export(request)
        
        lines = result.strip().split("\n")
        # Between entries there should be a blank line
        # Entry 1: "1", timestamp, "Alice: First", ""
        # Entry 2: "2", timestamp, "Bob: Second"
        assert "" in lines  # Blank line present

    def test_multiple_segments_complete_format(self):
        """Complete SRT format with multiple segments."""
        exporter = SrtExporter()
        transcript = Transcript(segments=[
            Segment(start=0.0, end=2.5, text="First segment", speaker="SPEAKER_00"),
            Segment(start=2.5, end=5.0, text="Second segment", speaker="SPEAKER_01"),
        ])
        request = ExportRequest(
            transcript=transcript,
            display_names={"SPEAKER_00": "Alice", "SPEAKER_01": "Bob"},
            format="srt",
            metadata={}
        )
        result = exporter.export(request)
        
        # Verify complete structure
        assert "1" in result
        assert "00:00:00,000 --> 00:00:02,500" in result
        assert "Alice: First segment" in result
        assert "2" in result
        assert "00:00:02,500 --> 00:00:05,000" in result
        assert "Bob: Second segment" in result
