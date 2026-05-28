"""Tests for ColorAssignment deep module."""

from api.models import Segment


class TestColorAssignmentInit:
    """Tests for buildIndexFromSegments behavior."""
    
    def test_build_index_assigns_colors_by_first_appearance(self):
        """buildIndexFromSegments assigns colors in order of first appearance."""
        from api.color_assignment import ColorAssignment
        
        # Segments with SPEAKER_00 appearing first, then SPEAKER_01
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
            Segment(start=1.0, end=2.0, text="Hi", speaker="SPEAKER_01"),
            Segment(start=2.0, end=3.0, text="More", speaker="SPEAKER_00"),
        ]
        
        color_assignment = ColorAssignment()
        color_assignment.build_index_from_segments(segments)
        
        # First speaker gets first color in palette
        assert color_assignment.get_color("SPEAKER_00") == "#E3746C"
        # Second speaker gets second color in palette
        assert color_assignment.get_color("SPEAKER_01") == "#4ECDC4"


class TestColorAssignmentGet:
    """Tests for get_color behavior."""
    
    def test_get_color_returns_default_for_unknown_speaker(self):
        """get_color returns first palette color for unknown speaker."""
        from api.color_assignment import ColorAssignment
        
        color_assignment = ColorAssignment()
        # Don't build index - should return default
        
        assert color_assignment.get_color("SPEAKER_99") == "#E3746C"
    
    def test_get_color_consistent_for_same_speaker(self):
        """get_color returns same color for same speaker ID."""
        from api.color_assignment import ColorAssignment
        
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
        ]
        
        color_assignment = ColorAssignment()
        color_assignment.build_index_from_segments(segments)
        
        color1 = color_assignment.get_color("SPEAKER_00")
        color2 = color_assignment.get_color("SPEAKER_00")
        
        assert color1 == color2
        assert color1 == "#E3746C"


class TestColorAssignmentPalette:
    """Tests for color palette behavior."""
    
    def test_palette_repeats_for_more_than_10_speakers(self):
        """Color palette repeats for more than 10 speakers."""
        from api.color_assignment import ColorAssignment, COLOR_PALETTE
        
        # Create 15 segments with unique speaker IDs
        segments = [
            Segment(start=float(i), end=float(i+1), text=f"Text {i}", speaker=f"SPEAKER_{i:02d}")
            for i in range(15)
        ]
        
        color_assignment = ColorAssignment()
        color_assignment.build_index_from_segments(segments)
        
        # First 10 speakers get each color once
        for i in range(10):
            expected_color = COLOR_PALETTE[i]
            assert color_assignment.get_color(f"SPEAKER_{i:02d}") == expected_color
        
        # 11th speaker should get first color again
        assert color_assignment.get_color("SPEAKER_10") == COLOR_PALETTE[0]
        # 12th speaker should get second color again
        assert color_assignment.get_color("SPEAKER_11") == COLOR_PALETTE[1]
        # And so on
        assert color_assignment.get_color("SPEAKER_14") == COLOR_PALETTE[4]


class TestColorAssignmentEdgeCases:
    """Edge case tests for ColorAssignment."""
    
    def test_build_index_empty_segments(self):
        """build_index_from_segments with empty list."""
        from api.color_assignment import ColorAssignment
        
        color_assignment = ColorAssignment()
        color_assignment.build_index_from_segments([])
        
        # Should return default color for any speaker
        assert color_assignment.get_color("SPEAKER_00") == "#E3746C"
    
    def test_build_index_single_speaker(self):
        """build_index_from_segments with single speaker."""
        from api.color_assignment import ColorAssignment
        
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
        ]
        
        color_assignment = ColorAssignment()
        color_assignment.build_index_from_segments(segments)
        
        assert color_assignment.get_color("SPEAKER_00") == "#E3746C"
    
    def test_build_index_duplicate_speaker_ids(self):
        """build_index_from_segments with duplicate speaker IDs."""
        from api.color_assignment import ColorAssignment
        
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
            Segment(start=1.0, end=2.0, text="Hi", speaker="SPEAKER_00"),
            Segment(start=2.0, end=3.0, text="More", speaker="SPEAKER_00"),
        ]
        
        color_assignment = ColorAssignment()
        color_assignment.build_index_from_segments(segments)
        
        # Should only assign one color for SPEAKER_00
        assert color_assignment.get_color("SPEAKER_00") == "#E3746C"
    
    def test_color_tied_to_raw_speaker_id(self):
        """Color is tied to raw speaker ID, not affected by display name changes."""
        from api.color_assignment import ColorAssignment
        
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
        ]
        
        color_assignment = ColorAssignment()
        color_assignment.build_index_from_segments(segments)
        
        color = color_assignment.get_color("SPEAKER_00")
        
        # Simulate renaming - color should remain the same
        # (ColorAssignment doesn't know about display names)
        assert color_assignment.get_color("SPEAKER_00") == color
        assert color == "#E3746C"
    
    def test_order_of_appearance_matters(self):
        """Color assignment respects order of first appearance."""
        from api.color_assignment import ColorAssignment
        
        # SPEAKER_01 appears first, then SPEAKER_00
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_01"),
            Segment(start=1.0, end=2.0, text="Hi", speaker="SPEAKER_00"),
        ]
        
        color_assignment = ColorAssignment()
        color_assignment.build_index_from_segments(segments)
        
        # SPEAKER_01 should get first color (appeared first)
        assert color_assignment.get_color("SPEAKER_01") == "#E3746C"
        # SPEAKER_00 should get second color (appeared second)
        assert color_assignment.get_color("SPEAKER_00") == "#4ECDC4"
