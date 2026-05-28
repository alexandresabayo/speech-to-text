"""SrtExporter - Produces SRT format with speaker prefixes.

Each Segment becomes an SRT entry with:
- Sequential index number (starting at 1)
- Timestamps in HH:MM:SS,mmm --> HH:MM:SS,mmm format
- Text content prefixed with display name (e.g., "Alice: Hello world")
- Blank lines between entries

Speaker labels use display names, not raw IDs.
"""

from api.models import Segment


def _format_timestamp(seconds: float) -> str:
    """Format seconds as HH:MM:SS,mmm for SRT format."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    # Round to nearest millisecond to avoid floating point issues
    milliseconds = round((secs % 1) * 1000)
    # Handle overflow (e.g., 999.999ms rounds to 1000ms = 1s)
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
    
    def export(self, segments: list[Segment], display_names: dict[str, str]) -> str:
        """Export segments to SRT format.
        
        Args:
            segments: List of Segment objects to export
            display_names: Mapping from raw speaker IDs to display names
            
        Returns:
            SRT formatted string
        """
        if not segments:
            return ""
        
        lines = []
        for i, seg in enumerate(segments, start=1):
            # Entry number
            lines.append(str(i))
            
            # Timestamp line
            start_ts = _format_timestamp(seg.start)
            end_ts = _format_timestamp(seg.end)
            lines.append(f"{start_ts} --> {end_ts}")
            
            # Text with speaker prefix
            speaker_label = display_names.get(seg.speaker, seg.speaker)
            lines.append(f"{speaker_label}: {seg.text}")
            
            # Blank line between entries
            lines.append("")
        
        # Join and strip trailing newline
        return "\n".join(lines).rstrip()
