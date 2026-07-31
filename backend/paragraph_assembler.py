"""paragraph_assembler - Pure domain logic for grouping segments into paragraphs.

Previously stranded inside asr.py, which drags in torch, transformers, and
soundfile as import side-effects. Moving here means tests for paragraph rules
can run in milliseconds without touching GPU or model infrastructure.

No ML dependencies. Safe to import from display code, export code, or tests.
"""

from backend.models import Paragraph, Segment


# Rule thresholds (seconds)
_PARAGRAPH_EVERY = 300.0       # soft break after sentence-ender
_MAX_PARAGRAPH = 600.0         # hard break regardless of content
_LONG_SILENCE_THRESHOLD = 10.0  # gap that sets preceded_by_long_silence
_SENTENCE_ENDERS = frozenset(".!?")


def assemble_paragraphs(segments: list[Segment]) -> list[Paragraph]:
    """Assemble segments into display paragraphs.

    Rules applied in priority order:
      1. New paragraph on speaker change
      2. Long silence gap (>10 s) → new paragraph with preceded_by_long_silence=True
      3. Forced hard break after 600 s of accumulated duration
      4. Soft break after 300 s when current segment ends a sentence

    Args:
        segments: Segment objects to group; need not be pre-sorted.

    Returns:
        Ordered list of Paragraph objects ready for display.
    """
    if not segments:
        return []

    sorted_segs = sorted(segments, key=lambda s: s.start)
    result: list[Paragraph] = []
    current: Paragraph | None = None
    accumulated = 0.0

    for i, seg in enumerate(sorted_segs):
        gap = seg.start - sorted_segs[i - 1].end if i > 0 else 0.0
        long_silence = gap > _LONG_SILENCE_THRESHOLD
        speaker_changed = current is None or seg.speaker != current.speaker
        seg_duration = seg.end - seg.start

        if current is None:
            current = Paragraph(
                speaker=seg.speaker,
                start=seg.start,
                words=[seg.text],
                preceded_by_long_silence=False,
            )
            accumulated = seg_duration

        elif speaker_changed:
            current.preceded_by_long_silence = long_silence
            result.append(current)
            current = Paragraph(
                speaker=seg.speaker,
                start=seg.start,
                words=[seg.text],
                preceded_by_long_silence=False,
            )
            accumulated = seg_duration

        elif long_silence:
            result.append(current)
            current = Paragraph(
                speaker=seg.speaker,
                start=seg.start,
                words=[seg.text],
                preceded_by_long_silence=True,
            )
            accumulated = seg_duration

        elif accumulated >= _MAX_PARAGRAPH:
            result.append(current)
            current = Paragraph(
                speaker=seg.speaker,
                start=seg.start,
                words=[seg.text],
                preceded_by_long_silence=False,
            )
            accumulated = seg_duration

        elif accumulated >= _PARAGRAPH_EVERY and seg.text and seg.text[-1] in _SENTENCE_ENDERS:
            result.append(current)
            current = Paragraph(
                speaker=seg.speaker,
                start=seg.start,
                words=[seg.text],
                preceded_by_long_silence=False,
            )
            accumulated = seg_duration

        else:
            current.words.append(seg.text)
            accumulated += seg_duration

    if current and current.words:
        result.append(current)

    return result
