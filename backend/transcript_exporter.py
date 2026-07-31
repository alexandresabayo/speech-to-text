"""TranscriptExporter - Orchestrator for all export formats.

Delegates to format-specific exporters based on the ``format`` argument.
``format`` is no longer part of ExportRequest — it is passed directly here
so the dispatch decision is visible at the call site and sub-exporters are
not handed a field they never read.
"""

from backend.json_exporter import JsonExporter
from backend.models import ExportRequest
from backend.srt_exporter import SrtExporter
from backend.text_exporter import TextExporter


class TranscriptExporter:
    """Orchestrator for all export formats."""

    def __init__(self) -> None:
        self._json_exporter = JsonExporter()
        self._srt_exporter = SrtExporter()
        self._text_exporter = TextExporter()

    def export(self, request: ExportRequest, format: str) -> str:
        """Export transcript to the specified format.

        Args:
            request: ExportRequest with transcript, display_names, and metadata.
                     The ``format`` field was removed from ExportRequest; pass
                     it as this positional argument instead.
            format: One of ``'json'``, ``'txt'``, or ``'srt'`` (case-insensitive).

        Returns:
            Exported string in the requested format.

        Raises:
            ValueError: If ``format`` is not recognised.
        """
        fmt = format.lower()

        if fmt == "json":
            return self._json_exporter.export(request)
        if fmt == "srt":
            return self._srt_exporter.export(request)
        if fmt == "txt":
            return self._text_exporter.export(request)

        raise ValueError(
            f"Unknown export format: {format!r}. "
            "Expected one of: 'json', 'srt', 'txt'."
        )
