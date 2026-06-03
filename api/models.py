"""Domain models for the transcription app.

Encodes the domain language from CONTEXT.md:
- AudioFile, Transcript, Segment, Speaker, Job, JobConfiguration
- Job lifecycle: Pending -> Processing -> Completed/Failed
- Relationships: Job produces Transcript, Transcript contains Segments

ExportRequest is also defined here as a lightweight dataclass used by all
format exporters; placing it alongside Transcript avoids circular imports.
"""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import NewType

from pydantic import BaseModel, Field, field_validator


# Semantic type for job identifiers
JobId = NewType("JobId", str)


class JobStatus(Enum):
    """Type-safe job lifecycle states."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobStage(Enum):
    """Type-safe job processing stages for progress tracking (004-c)."""
    UPLOADING = "uploading"
    DIARIZING = "diarizing"
    TRANSCRIBING = "transcribing"
    ASSEMBLING = "assembling"


class JobConfiguration(BaseModel):
    """Input contract for creating a Job.

    Contains the ASR model selection, language, and speaker count.
    """
    asr_model: str
    language: str
    num_speakers: int = Field(default=2, ge=1)


class Segment(BaseModel):
    """Atomic unit of a Transcript.

    A contiguous block of speech by one Speaker, with start and end times.
    """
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
        """Render paragraphs for display with timestamps."""
        output_lines = []
        for i, p in enumerate(paragraphs):
            if p.preceded_by_long_silence and i > 0:
                output_lines.append("")
            output_lines.append(f"[{p.start:.2f}] {p.speaker}: {' '.join(p.words)}")
        return "\n".join(output_lines)


class Transcript(BaseModel):
    """Structured output of ASR.

    Contains zero or more Segments, each attributed to a Speaker.
    """
    segments: list[Segment]


class Job(BaseModel):
    """Stateful work unit that processes one Audio File and produces one Transcript."""
    id: JobId
    audio_path: Path
    config: JobConfiguration
    status: JobStatus
    transcript: Transcript | None = None
    error: str | None = None
    current_stage: JobStage | None = None  # Progress tracking (004-c)


@dataclass
class ExportRequest:
    """Uniform input contract for all transcript export operations.

    Using a single type across JsonExporter, SrtExporter, and TextExporter
    eliminates the inconsistent per-exporter signatures that previously
    required callers to pre-render paragraphs or pass different argument
    shapes depending on the output format.
    """
    transcript: Transcript
    display_names: dict[str, str]
    format: str          # 'json' | 'txt' | 'srt' (case-insensitive)
    metadata: dict
