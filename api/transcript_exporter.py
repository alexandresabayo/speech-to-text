"""TranscriptExporter - Orchestrator for all export formats.

Delegates to format-specific exporters based on the format parameter.
"""

from api.json_exporter import JsonExporter
from api.models import Segment, Transcript
from api.srt_exporter import SrtExporter
from api.text_exporter import TextExporter


class TranscriptExporter:
    """Orchestrator for all export formats."""
    
    def __init__(self):
        self._json_exporter = JsonExporter()
        self._srt_exporter = SrtExporter()
        self._text_exporter = TextExporter()
    
    def export(self, transcript: Transcript, display_names: dict[str, str], 
               format: str, metadata: dict) -> str:
        """Export transcript to specified format.
        
        Args:
            transcript: Transcript containing Segments
            display_names: Mapping from raw speaker IDs to display names
            format: One of 'json', 'txt', 'srt' (case-insensitive)
            metadata: Metadata dictionary for header/footer (used by txt)
            
        Returns:
            Exported string in requested format
            
        Raises:
            ValueError: If format is unknown
        """
        format_lower = format.lower()
        
        if format_lower == "json":
            return self._json_exporter.export(transcript)
        
        elif format_lower == "srt":
            segments = transcript.segments
            return self._srt_exporter.export(segments, display_names)
        
        elif format_lower == "txt":
            # Render transcript as simple paragraphs for text export
            paragraphs = self._render_paragraphs(transcript, display_names)
            return self._text_exporter.export(paragraphs, metadata)
        
        else:
            raise ValueError(f"Unknown export format: {format}")
    
    def _render_paragraphs(self, transcript: Transcript, 
                           display_names: dict[str, str]) -> str:
        """Render transcript segments as simple paragraphs.
        
        Groups consecutive segments by the same speaker into paragraphs.
        Each paragraph: "DisplayName: segment_text segment_text..."
        """
        if not transcript.segments:
            return ""
        
        lines = []
        current_speaker = None
        current_texts = []
        
        for seg in transcript.segments:
            speaker_label = display_names.get(seg.speaker, seg.speaker)
            
            if speaker_label != current_speaker:
                # Flush previous paragraph
                if current_speaker is not None:
                    lines.append(f"{current_speaker}: {' '.join(current_texts)}")
                # Start new paragraph
                current_speaker = speaker_label
                current_texts = [seg.text]
            else:
                current_texts.append(seg.text)
        
        # Flush last paragraph
        if current_speaker is not None:
            lines.append(f"{current_speaker}: {' '.join(current_texts)}")
        
        return "\n".join(lines)
