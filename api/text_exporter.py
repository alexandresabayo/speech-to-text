"""TextExporter - Produces prototype-compatible plain text.

Output format matches prototype/transcribe_wav.py exactly:
- Metadata header (filename, model, duration, processing time)
- Separator line (70 equals signs)
- Transcript content (pre-rendered paragraphs)
- Separator line (70 equals signs)
- Metadata footer (peak VRAM)
"""

SEPARATOR = "=" * 70


class TextExporter:
    """Produces prototype-compatible plain text export."""
    
    def export(self, paragraphs: str, metadata: dict) -> str:
        """Export to plain text format.
        
        Args:
            paragraphs: Pre-rendered transcript content as string
            metadata: Dictionary containing filename, model, duration, 
                     processing_time, and gpu info
                     
        Returns:
            Plain text in prototype format
        """
        # Build header
        header_lines = [
            f"Transcription: {metadata.get('filename', 'unknown')}",
            f"Model        : {metadata.get('model', 'unknown')}",
            f"Duration     : {metadata.get('duration', 0):.1f} seconds",
            f"Generated in : {metadata.get('processing_time', 0):.1f} seconds",
        ]
        header = "\n".join(header_lines)
        
        # Build footer
        gpu = metadata.get("gpu", {})
        peak_vram = gpu.get("peak_vram_gb")
        peak_vram_str = f"{peak_vram:.2f} GB" if peak_vram is not None else "N/A"
        footer = f"Peak VRAM: {peak_vram_str}"
        
        # Assemble full output
        parts = [
            header,
            "",
            SEPARATOR,
            "",
            paragraphs,
            "",
            SEPARATOR,
            "",
            footer,
            "",
        ]
        return "\n".join(parts)
