"""Domain models for the transcription app.

Encodes the domain language from CONTEXT.md:
- AudioFile, Transcript, Segment, Speaker, Job, JobConfiguration
- Job lifecycle: Pending -> Processing -> Completed/Failed
- Relationships: Job produces Transcript, Transcript contains Segments

ExportRequest is defined here as a lightweight dataclass used by all format
exporters.  The ``format`` field was removed: it was only ever read by
TranscriptExporter for dispatch, never by any sub-exporter.  It is now a
positional argument on TranscriptExporter.export(), which makes the dispatch
path visible in the calling code and prevents sub-exporters from receiving a
field they explicitly ignore.
"""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import NewType

from pydantic import BaseModel, Field, field_validator


JobId = NewType("JobId", str)


class JobStatus(Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobStage(Enum):
    UPLOADING = "uploading"
    DIARIZING = "diarizing"
    TRANSCRIBING = "transcribing"
    ASSEMBLING = "assembling"


class JobConfiguration(BaseModel):
    """Input contract for creating a Job."""
    asr_model: str
    language: str
    num_speakers: int = Field(default=2, ge=1)


class Segment(BaseModel):
    """Atomic unit of a Transcript."""
    start: float
    end: float
    text: str
    speaker: str

    @field_validator("end")
    @classmethod
    def end_must_be_after_start(cls, v: float, info) -> float:
        start = info.data.get("start")
        if start is not None and v < start:
            raise ValueError("end must be >= start")
        return v


class Paragraph(BaseModel):
    """Display-only grouping of consecutive segments from the same speaker."""
    speaker: str
    start: float
    words: list[str]
    preceded_by_long_silence: bool = False

    @staticmethod
    def render_for_display(paragraphs: list["Paragraph"]) -> str:
        output_lines = []
        for i, p in enumerate(paragraphs):
            if p.preceded_by_long_silence and i > 0:
                output_lines.append("")
            output_lines.append(f"[{p.start:.2f}] {p.speaker}: {' '.join(p.words)}")
        return "\n".join(output_lines)


class Transcript(BaseModel):
    """Structured output of ASR."""
    segments: list[Segment]


class Job(BaseModel):
    """Stateful work unit that processes one Audio File and produces one Transcript."""
    id: JobId
    audio_path: Path
    config: JobConfiguration
    status: JobStatus
    transcript: Transcript | None = None
    error: str | None = None
    current_stage: JobStage | None = None


@dataclass
class ExportRequest:
    """Uniform input contract for all transcript export operations.

    Each sub-exporter reads a subset of these fields:

        Sub-exporter      transcript  display_names  metadata
        JsonExporter         ✓         —  (ignored)   —  (ignored)
        SrtExporter          ✓         ✓              —  (ignored)
        TextExporter         ✓         ✓              ✓

    The ``format`` field was removed.  It was only ever used by
    TranscriptExporter for dispatch and was never read by any sub-exporter.
    Pass the desired format directly to TranscriptExporter.export().
    """
    transcript: Transcript
    display_names: dict[str, str]
    metadata: dict
