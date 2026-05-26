"""Tests for paragraph output formatting."""

import pytest
from api.models import Paragraph, Segment, Transcript


def test_render_for_display_no_timestamps():
    paragraphs = [
        Paragraph(speaker="SPEAKER_00", start=0.0, words=["hello", "world"], preceded_by_long_silence=False),
    ]
    output = Paragraph.render_for_display(paragraphs)
    assert "0.0" not in output
    assert "SPEAKER_00: hello world" in output


def test_long_silence_adds_blank_line():
    paragraphs = [
        Paragraph(speaker="SPEAKER_00", start=0.0, words=["first"], preceded_by_long_silence=False),
        Paragraph(speaker="SPEAKER_00", start=20.0, words=["second"], preceded_by_long_silence=True),
    ]
    output = Paragraph.render_for_display(paragraphs)
    lines = output.split("\n")
    assert lines[1] == ""


def test_existing_serialization_unchanged():
    transcript = Transcript(segments=[
        Segment(start=0.0, end=5.0, text="hello", speaker="SPEAKER_00"),
    ])
    serialized = transcript.model_dump()
    assert serialized["segments"][0]["start"] == 0.0
    assert serialized["segments"][0]["end"] == 5.0
