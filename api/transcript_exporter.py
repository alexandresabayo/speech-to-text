"""TranscriptExporter - Orchestrator for all export formats.

Delegates to format-specific exporters based on ExportRequest.format.
All sub-exporters now share the same ExportRequest interface, so this
module no longer needs to know which pre-processing each format requires.
"""

from api.json_exporter import JsonExporter
from api.models import ExportRequest
from api.srt_exporter import SrtExporter
from api.text_exporter import TextExporter


class TranscriptExporter:
    """Orchestrator for all export formats."""

    def __init__(self) -> None:
        self._json_exporter = JsonExporter()
        self._srt_exporter = SrtExporter()
        self._text_exporter = TextExporter()

    def export(self, request: ExportRequest) -> str:
        """Export transcript to the format specified in the request.

        Args:
            request: ExportRequest with transcript, display_names,
                     format ('json' | 'txt' | 'srt'), and metadata

        Returns:
            Exported string in the requested format

        Raises:
            ValueError: If request.format is not recognised
        """
        fmt = request.format.lower()

        if fmt == "json":
            return self._json_exporter.export(request)
        if fmt == "srt":
            return self._srt_exporter.export(request)
        if fmt == "txt":
            return self._text_exporter.export(request)

        raise ValueError(
            f"Unknown export format: {request.format!r}. "
            "Expected one of: 'json', 'srt', 'txt'."
        )
