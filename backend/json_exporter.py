"""JsonExporter - Produces canonical JSON per ADR-0003.

Output is a flat list of Segment objects with raw speaker IDs only.
No metadata wrapper, no display names, no paragraphs.
"""

import json

from backend.models import ExportRequest


class JsonExporter:
    """Produces canonical JSON output per ADR-0003."""

    def export(self, request: ExportRequest) -> str:
        """Export transcript to canonical JSON format.

        display_names in the request are intentionally ignored — raw speaker
        IDs are the canonical representation in JSON exports (ADR-0003).

        Args:
            request: ExportRequest containing the Transcript to export

        Returns:
            JSON string — a flat list of Segment objects
        """
        segments_data = [
            {
                "start": seg.start,
                "end": seg.end,
                "text": seg.text,
                "speaker": seg.speaker,
            }
            for seg in request.transcript.segments
        ]
        return json.dumps(segments_data)
