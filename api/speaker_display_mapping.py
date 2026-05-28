"""SpeakerDisplayMapping - Maintains mapping from raw speaker IDs to display names.

This is a presentation-only concern. The canonical Transcript always retains
raw speaker IDs (SPEAKER_00, etc.). Display names are applied in the UI and
in human-readable exports (TXT, SRT, clipboard) but never in JSON exports.
"""


class SpeakerDisplayMapping:
    """Maps raw speaker IDs to user-friendly display names."""
    
    def __init__(self):
        self._mappings: dict[str, str] = {}
    
    def init_from_segments(self, segments: list) -> None:
        """Initialize mapping from segments, auto-generating 'Speaker N' names.
        
        Names are assigned in order of first appearance of each unique speaker ID.
        
        Args:
            segments: List of Segment objects with speaker IDs
        """
        seen: dict[str, str] = {}
        i = 1
        for seg in segments:
            speaker_id = seg.speaker
            if speaker_id not in seen:
                seen[speaker_id] = f"Speaker {i}"
                i += 1
        self._mappings = seen
    
    def get_display_name(self, speaker_id: str) -> str:
        """Get display name for a speaker ID.
        
        Args:
            speaker_id: Raw speaker ID (e.g., "SPEAKER_00")
            
        Returns:
            Display name (e.g., "Speaker 1") or raw ID if not mapped
        """
        return self._mappings.get(speaker_id, speaker_id)
    
    def rename_speaker(self, speaker_id: str, new_name: str) -> None:
        """Rename a speaker.
        
        Args:
            speaker_id: Raw speaker ID to rename
            new_name: New display name
        """
        if new_name and new_name.strip():
            self._mappings[speaker_id] = new_name
        else:
            # Empty/whitespace - revert to raw ID
            if speaker_id in self._mappings:
                del self._mappings[speaker_id]
    
    def get_all_mappings(self) -> dict[str, str]:
        """Get all current mappings.
        
        Returns:
            Dictionary mapping raw speaker IDs to display names
        """
        return self._mappings.copy()
