"""ColorAssignment - Assigns consistent, distinct colors to speakers.

Colors are assigned by first appearance order and tied to raw speaker IDs,
not display names. Renaming a speaker does not change its color.
"""

# Predefined palette of 6 muted, desaturated colors optimized for dark backgrounds
COLOR_PALETTE = [
    "#B07A6E",  # muted terracotta
    "#6A9BAF",  # muted steel blue
    "#7A9E82",  # muted sage
    "#B09A6A",  # muted amber
    "#9A7AAF",  # muted violet
    "#6A9A9A",  # muted teal
]


class ColorAssignment:
    """Assigns colors to speaker IDs."""
    
    def __init__(self):
        self._speaker_colors: dict[str, str] = {}
        self._speaker_order: list[str] = []
    
    def build_index_from_segments(self, segments: list) -> None:
        """Build color index from segments based on first appearance order.
        
        Args:
            segments: List of Segment objects with speaker IDs
        """
        seen: dict[str, bool] = {}
        for seg in segments:
            speaker_id = seg.speaker
            if speaker_id not in seen:
                seen[speaker_id] = True
                self._speaker_order.append(speaker_id)
        
        # Assign colors in order of first appearance
        for i, speaker_id in enumerate(self._speaker_order):
            color_index = i % len(COLOR_PALETTE)
            self._speaker_colors[speaker_id] = COLOR_PALETTE[color_index]
    
    def get_color(self, speaker_id: str) -> str:
        """Get color for a speaker ID.
        
        Args:
            speaker_id: Raw speaker ID (e.g., "SPEAKER_00")
            
        Returns:
            Color hex code (e.g., "#E3746C")
        """
        return self._speaker_colors.get(speaker_id, COLOR_PALETTE[0])
