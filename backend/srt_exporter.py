"""SrtExporter - Produces SRT format with speaker prefixes.

Each Segment becomes an SRT entry with:
- Sequential index number (starting at 1)
- Timestamps in HH:MM:SS,mmm --> HH:MM:SS,mmm format
- Text content prefixed with display name (e.g., "Alice: Hello world")
- Blank lines between entries

Speaker labels use display names from the ExportRequest, not raw IDs.
"""

from backend.models import ExportRequest, Segment


def _format_timestamp(seconds: float) -> str:
    """Format seconds as HH:MM:SS,mmm for SRT format."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    milliseconds = round((secs % 1) * 1000)
    # Handle overflow (e.g. 999.999 ms rounds to 1000 ms = 1 s)
    if milliseconds >= 1000:
        milliseconds = 0
        secs = int(secs) + 1
        if secs >= 60:
            secs = 0
            minutes += 1
            if minutes >= 60:
                minutes = 0
                hours += 1
    return f"{hours:02d}:{minutes:02d}:{int(secs):02d},{milliseconds:03d}"


class SrtExporter:
    """Produces SRT format with speaker prefixes."""

    def export(self, request: ExportRequest) -> str:
        """Export transcript to SRT format.

        Args:
            request: ExportRequest containing Transcript and display_names

        Returns:
            SRT formatted string, empty string if no segments
        """
        segments = request.transcript.segments
        if not segments:
            return ""

        lines = []
        for i, seg in enumerate(segments, start=1):
            lines.append(str(i))
            lines.append(
                f"{_format_timestamp(seg.start)} --> {_format_timestamp(seg.end)}"
            )
            speaker_label = request.display_names.get(seg.speaker, seg.speaker)
            lines.append(f"{speaker_label}: {seg.text}")
            lines.append("")

        return "\n".join(lines).rstrip()
