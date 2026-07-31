"""TextExporter - Produces prototype-compatible plain text.

Output format matches prototype/transcribe_wav.py exactly:
- Metadata header (filename, model, duration, processing time)
- Separator line (70 equals signs)
- Transcript content (speaker paragraphs)
- Separator line (70 equals signs)
- Metadata footer (peak VRAM)

Previously TextExporter accepted pre-rendered paragraphs as a string,
meaning its caller had to do real work before calling it. Now it accepts
an ExportRequest and renders paragraphs internally, consistent with the
other sub-exporters.
"""

from backend.models import ExportRequest

_SEPARATOR = "=" * 70


class TextExporter:
    """Produces prototype-compatible plain text export."""

    def export(self, request: ExportRequest) -> str:
        """Export to plain text format.

        Args:
            request: ExportRequest containing Transcript, display_names,
                     and metadata

        Returns:
            Plain text in prototype format
        """
        paragraphs = self._render_paragraphs(request)
        return self._format_output(paragraphs, request.metadata)

    # ── Internal helpers ──────────────────────────────────────────────────

    def _render_paragraphs(self, request: ExportRequest) -> str:
        """Group consecutive same-speaker segments into labelled paragraphs.

        Each paragraph: "DisplayName: text text text..."

        Previously this lived in TranscriptExporter._render_paragraphs and
        was called before constructing TextExporter's old (paragraphs: str)
        argument. Moving it here makes the caller interface uniform.
        """
        if not request.transcript.segments:
            return ""

        lines: list[str] = []
        current_speaker: str | None = None
        current_texts: list[str] = []

        for seg in request.transcript.segments:
            speaker_label = request.display_names.get(seg.speaker, seg.speaker)

            if speaker_label != current_speaker:
                if current_speaker is not None:
                    lines.append(f"{current_speaker}: {' '.join(current_texts)}")
                current_speaker = speaker_label
                current_texts = [seg.text]
            else:
                current_texts.append(seg.text)

        if current_speaker is not None:
            lines.append(f"{current_speaker}: {' '.join(current_texts)}")

        return "\n".join(lines)

    def _format_output(self, paragraphs: str, metadata: dict) -> str:
        """Assemble header, body, and footer into the final text document."""
        header_lines = [
            f"Transcription: {metadata.get('filename', 'unknown')}",
            f"Model        : {metadata.get('model', 'unknown')}",
            f"Duration     : {metadata.get('duration', 0):.1f} seconds",
            f"Generated in : {metadata.get('processing_time', 0):.1f} seconds",
        ]

        gpu = metadata.get("gpu", {})
        peak_vram = gpu.get("peak_vram_gb")
        peak_vram_str = f"{peak_vram:.2f} GB" if peak_vram is not None else "N/A"

        parts = [
            "\n".join(header_lines),
            "",
            _SEPARATOR,
            "",
            paragraphs,
            "",
            _SEPARATOR,
            "",
            f"Peak VRAM: {peak_vram_str}",
            "",
        ]
        return "\n".join(parts)
