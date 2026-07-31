"""Tests for paragraph assembly functionality."""

import pytest
from backend.models import Segment, Paragraph
from backend.asr import assemble_paragraphs


def test_same_speaker_segments_merge():
    segments = [
        Segment(start=0.0, end=5.0, text="hello world", speaker="SPEAKER_00"),
        Segment(start=5.0, end=10.0, text="this is a test", speaker="SPEAKER_00"),
    ]
    paragraphs = assemble_paragraphs(segments)
    assert len(paragraphs) == 1
    assert paragraphs[0].words == ["hello world", "this is a test"]


def test_speaker_change_splits_paragraphs():
    segments = [
        Segment(start=0.0, end=5.0, text="hello", speaker="SPEAKER_00"),
        Segment(start=5.0, end=10.0, text="world", speaker="SPEAKER_01"),
    ]
    paragraphs = assemble_paragraphs(segments)
    assert len(paragraphs) == 2
    assert paragraphs[0].speaker == "SPEAKER_00"
    assert paragraphs[1].speaker == "SPEAKER_01"


def test_long_silence_sets_flag():
    segments = [
        Segment(start=0.0, end=5.0, text="first", speaker="SPEAKER_00"),
        Segment(start=20.0, end=25.0, text="after silence", speaker="SPEAKER_00"),
    ]
    paragraphs = assemble_paragraphs(segments)
    assert len(paragraphs) == 2
    assert paragraphs[1].preceded_by_long_silence is True


def test_raw_segments_unchanged():
    segments = [
        Segment(start=0.0, end=5.0, text="hello", speaker="SPEAKER_00"),
        Segment(start=5.0, end=10.0, text="world", speaker="SPEAKER_00"),
    ]
    original_text = segments[0].text
    assemble_paragraphs(segments)
    assert segments[0].text == original_text
    assert len(segments) == 2
