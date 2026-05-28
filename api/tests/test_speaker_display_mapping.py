"""Tests for SpeakerDisplayMapping deep module."""

from api.models import Segment


class TestSpeakerDisplayMappingInit:
    """Tests for init_from_segments behavior."""
    
    def test_init_from_segments_generates_speaker_numbers_by_first_appearance(self):
        """init_from_segments generates 'Speaker N' names in order of first appearance."""
        from api.speaker_display_mapping import SpeakerDisplayMapping
        
        # Segments with SPEAKER_00 appearing first, then SPEAKER_01
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
            Segment(start=1.0, end=2.0, text="Hi", speaker="SPEAKER_01"),
            Segment(start=2.0, end=3.0, text="More", speaker="SPEAKER_00"),
        ]
        
        mapping = SpeakerDisplayMapping()
        mapping.init_from_segments(segments)
        
        assert mapping.get_display_name("SPEAKER_00") == "Speaker 1"
        assert mapping.get_display_name("SPEAKER_01") == "Speaker 2"


class TestSpeakerDisplayMappingGet:
    """Tests for get_display_name behavior."""
    
    def test_get_display_name_returns_raw_id_for_unknown_speaker(self):
        """get_display_name returns raw speaker ID when not in mapping."""
        from api.speaker_display_mapping import SpeakerDisplayMapping
        
        mapping = SpeakerDisplayMapping()
        # Don't initialize - mapping should be empty
        
        assert mapping.get_display_name("SPEAKER_99") == "SPEAKER_99"
    
    def test_get_display_name_returns_mapped_name_for_known_speaker(self):
        """get_display_name returns display name for known speaker ID."""
        from api.speaker_display_mapping import SpeakerDisplayMapping
        
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
        ]
        
        mapping = SpeakerDisplayMapping()
        mapping.init_from_segments(segments)
        
        assert mapping.get_display_name("SPEAKER_00") == "Speaker 1"


class TestSpeakerDisplayMappingRename:
    """Tests for rename_speaker behavior."""
    
    def test_rename_speaker_updates_display_name(self):
        """rename_speaker updates the display name for a speaker."""
        from api.speaker_display_mapping import SpeakerDisplayMapping
        
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
        ]
        
        mapping = SpeakerDisplayMapping()
        mapping.init_from_segments(segments)
        
        assert mapping.get_display_name("SPEAKER_00") == "Speaker 1"
        
        mapping.rename_speaker("SPEAKER_00", "Alice")
        
        assert mapping.get_display_name("SPEAKER_00") == "Alice"
    
    def test_rename_speaker_empty_name_reverts_to_raw_id(self):
        """rename_speaker with empty name reverts to raw speaker ID."""
        from api.speaker_display_mapping import SpeakerDisplayMapping
        
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
        ]
        
        mapping = SpeakerDisplayMapping()
        mapping.init_from_segments(segments)
        mapping.rename_speaker("SPEAKER_00", "Alice")
        
        assert mapping.get_display_name("SPEAKER_00") == "Alice"
        
        mapping.rename_speaker("SPEAKER_00", "")
        
        assert mapping.get_display_name("SPEAKER_00") == "SPEAKER_00"
    
    def test_rename_speaker_whitespace_only_reverts_to_raw_id(self):
        """rename_speaker with whitespace-only name reverts to raw speaker ID."""
        from api.speaker_display_mapping import SpeakerDisplayMapping
        
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
        ]
        
        mapping = SpeakerDisplayMapping()
        mapping.init_from_segments(segments)
        mapping.rename_speaker("SPEAKER_00", "Alice")
        
        mapping.rename_speaker("SPEAKER_00", "   ")
        
        assert mapping.get_display_name("SPEAKER_00") == "SPEAKER_00"


class TestSpeakerDisplayMappingGetAll:
    """Tests for get_all_mappings behavior."""
    
    def test_get_all_mappings_returns_all_current_mappings(self):
        """get_all_mappings returns complete dictionary of all mappings."""
        from api.speaker_display_mapping import SpeakerDisplayMapping
        
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
            Segment(start=1.0, end=2.0, text="Hi", speaker="SPEAKER_01"),
        ]
        
        mapping = SpeakerDisplayMapping()
        mapping.init_from_segments(segments)
        
        all_mappings = mapping.get_all_mappings()
        
        assert all_mappings == {"SPEAKER_00": "Speaker 1", "SPEAKER_01": "Speaker 2"}
    
    def test_get_all_mappings_returns_copy(self):
        """get_all_mappings returns a copy, not the internal dict."""
        from api.speaker_display_mapping import SpeakerDisplayMapping
        
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
        ]
        
        mapping = SpeakerDisplayMapping()
        mapping.init_from_segments(segments)
        
        all_mappings = mapping.get_all_mappings()
        all_mappings["SPEAKER_00"] = "Modified"
        
        # Original should be unchanged
        assert mapping.get_display_name("SPEAKER_00") == "Speaker 1"
    
    def test_get_all_mappings_empty_when_no_segments(self):
        """get_all_mappings returns empty dict when no segments initialized."""
        from api.speaker_display_mapping import SpeakerDisplayMapping
        
        mapping = SpeakerDisplayMapping()
        
        assert mapping.get_all_mappings() == {}


class TestSpeakerDisplayMappingEdgeCases:
    """Edge case tests for SpeakerDisplayMapping."""
    
    def test_init_from_segments_empty_list(self):
        """init_from_segments with empty list creates no mappings."""
        from api.speaker_display_mapping import SpeakerDisplayMapping
        
        mapping = SpeakerDisplayMapping()
        mapping.init_from_segments([])
        
        assert mapping.get_all_mappings() == {}
        assert mapping.get_display_name("SPEAKER_00") == "SPEAKER_00"
    
    def test_init_from_segments_duplicate_speaker_ids(self):
        """init_from_segments with duplicate speaker IDs only maps once."""
        from api.speaker_display_mapping import SpeakerDisplayMapping
        
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
            Segment(start=1.0, end=2.0, text="Hi", speaker="SPEAKER_00"),
            Segment(start=2.0, end=3.0, text="More", speaker="SPEAKER_00"),
        ]
        
        mapping = SpeakerDisplayMapping()
        mapping.init_from_segments(segments)
        
        # Should only have one mapping for SPEAKER_00
        assert mapping.get_all_mappings() == {"SPEAKER_00": "Speaker 1"}
    
    def test_rename_speaker_adds_new_speaker(self):
        """rename_speaker can add a new speaker not in initial segments."""
        from api.speaker_display_mapping import SpeakerDisplayMapping
        
        mapping = SpeakerDisplayMapping()
        mapping.rename_speaker("SPEAKER_99", "NewSpeaker")
        
        assert mapping.get_display_name("SPEAKER_99") == "NewSpeaker"
    
    def test_rename_speaker_preserves_other_mappings(self):
        """rename_speaker only affects the specified speaker."""
        from api.speaker_display_mapping import SpeakerDisplayMapping
        
        segments = [
            Segment(start=0.0, end=1.0, text="Hello", speaker="SPEAKER_00"),
            Segment(start=1.0, end=2.0, text="Hi", speaker="SPEAKER_01"),
        ]
        
        mapping = SpeakerDisplayMapping()
        mapping.init_from_segments(segments)
        mapping.rename_speaker("SPEAKER_00", "Alice")
        
        assert mapping.get_display_name("SPEAKER_00") == "Alice"
        assert mapping.get_display_name("SPEAKER_01") == "Speaker 2"
