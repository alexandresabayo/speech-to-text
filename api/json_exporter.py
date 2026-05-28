"""JsonExporter - Produces canonical JSON per ADR-0003.

Output is a flat list of Segment objects with raw speaker IDs only.
No metadata wrapper, no display names, no paragraphs.
"""

import json

from api.models import Transcript


class JsonExporter:
    """Produces canonical JSON output per ADR-0003."""
    
    def export(self, transcript: Transcript) -> str:
        """Export transcript to canonical JSON format.
        
        Args:
            transcript: Transcript containing Segments to export
            
        Returns:
            JSON string representing a flat list of Segment objects
        """
        segments_data = [
            {
                "start": seg.start,
                "end": seg.end,
                "text": seg.text,
                "speaker": seg.speaker,
            }
            for seg in transcript.segments
        ]
        return json.dumps(segments_data)
