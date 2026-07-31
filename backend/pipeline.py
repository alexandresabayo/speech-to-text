"""pipeline - TranscriptionPipeline and ProgressReporter.

Separating orchestration logic from main.py means:

  - The pipeline can be exercised in tests with a RecordingProgressReporter
    (no GPU, no HTTP server, no queue required).
  - main.py's upload() handler only knows about HTTP concerns.
  - The untyped SSE dict protocol is replaced by a typed Protocol.

Usage in tests::

    recorder = RecordingProgressReporter()
    pipeline = TranscriptionPipeline()
    pipeline.run(fake_job, recorder)
    assert recorder.done_called
    assert recorder.step_labels == ["Speaker detection", "Automatic Speech Recognition", "Assembling transcript"]
"""

import time
import gc
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import torch

from backend.models import JobConfiguration, Paragraph, Transcript


# ── Input contract ────────────────────────────────────────────────────────────

@dataclass
class PipelineJob:
    """All inputs required for one transcription pipeline run."""
    job_id: str
    audio_path: Path
    config: JobConfiguration
    original_filename: str


# ── Progress reporter Protocol ────────────────────────────────────────────────

class ProgressReporter(Protocol):
    """Typed sink for pipeline progress events."""

    def step_start(self, step: int, total: int, label: str) -> None: ...
    def step_complete(self, step: int) -> None: ...
    def chunk(self, current: int, total: int, elapsed: float, duration: float) -> None:
        """elapsed = audio-timeline offset of the chunk start (not wall-clock time);
        duration = total audio length. Together they render a 'position / total'
        progress readout, not per-chunk timing."""
        ...
    def done(self, transcript: Transcript, paragraphs: list[Paragraph], metadata: dict) -> None: ...
    def error(self, message: str, partial: Transcript | None) -> None: ...


# ── Recording reporter (for tests) ───────────────────────────────────────────

class RecordingProgressReporter:
    """Captures all pipeline events for assertion in tests.

    No GPU, no queue, no HTTP server required::

        reporter = RecordingProgressReporter()
        pipeline.run(job, reporter)
        assert reporter.done_called
    """

    def __init__(self) -> None:
        self.events: list[dict] = []
        self.done_called = False
        self.error_called = False
        self.step_labels: list[str] = []
        self.chunks: list[dict] = []
        self.final_transcript: Transcript | None = None
        self.final_metadata: dict = {}
        self.error_message: str | None = None
        self.partial_transcript: Transcript | None = None

    def step_start(self, step: int, total: int, label: str) -> None:
        self.events.append({"type": "step_start", "step": step, "total": total, "label": label})
        self.step_labels.append(label)

    def step_complete(self, step: int) -> None:
        self.events.append({"type": "step_complete", "step": step})

    def chunk(self, current: int, total: int, elapsed: float, duration: float) -> None:
        entry = {"type": "chunk", "current": current, "total": total,
                 "elapsed": elapsed, "duration": duration}
        self.events.append(entry)
        self.chunks.append(entry)

    def done(self, transcript: Transcript, paragraphs: list[Paragraph], metadata: dict) -> None:
        self.events.append({"type": "done"})
        self.done_called = True
        self.final_transcript = transcript
        self.final_metadata = metadata

    def error(self, message: str, partial: Transcript | None) -> None:
        self.events.append({"type": "error", "message": message})
        self.error_called = True
        self.error_message = message
        self.partial_transcript = partial


# ── Pipeline ──────────────────────────────────────────────────────────────────

def _step_labels(num_speakers: int) -> list[str]:
    # "Speaker detection" would be misleading when num_speakers==1 — run() skips
    # diarization entirely in that case.
    if num_speakers > 1:
        return ["Speaker detection", "Automatic Speech Recognition", "Assembling transcript"]
    return ["Analyzing audio", "Automatic Speech Recognition", "Assembling transcript"]


class TranscriptionPipeline:
    """Orchestrates diarization → ASR → paragraph assembly.

    All side-effects are reported through the ProgressReporter Protocol,
    keeping the pipeline decoupled from HTTP, queues, and serialisation.
    """

    TOTAL_STEPS = 3

    def run(self, job: PipelineJob, reporter: ProgressReporter) -> None:
        """Execute the full transcription pipeline.

        Steps:
          1. Speaker diarization (skipped when num_speakers == 1)
          2. ASR with per-chunk progress callbacks
          3. Paragraph assembly

        Metadata is assembled by MetadataCollector — no inline GPU probing here.
        """
        from backend.audio_io import audio_duration as get_duration
        from backend.asr import ChunkProcessingError, asr_only
        from backend.diarization import diarize
        from backend.metadata_collector import MetadataCollector
        from backend.paragraph_assembler import assemble_paragraphs

        labels = _step_labels(job.config.num_speakers)
        processing_start: float | None = None

        try:
            duration_s = get_duration(job.audio_path)

            # ── Step 1: Diarization ──────────────────────────────────────
            processing_start = time.time()
            reporter.step_start(1, self.TOTAL_STEPS, labels[0])

            diarization_segments: list[tuple[float, float, str]] = []
            if job.config.num_speakers > 1:
                try:
                    result = diarize(job.audio_path, num_speakers=job.config.num_speakers)
                    diarization_segments = [
                        (seg.start, seg.end, seg.speaker)
                        for seg in result.segments
                    ]
                except Exception as exc:
                    # Unlike asr.transcribe_with_diarization(), we do not fall back to
                    # single-speaker here — the SSE client expects a definitive error/done
                    # signal, not a silent quality downgrade. Keep these paths in sync if
                    # that policy changes.
                    reporter.error(f"Diarization failed: {exc}", None)
                    return

            reporter.step_complete(1)

            # ── Step 2: ASR ──────────────────────────────────────────────
            reporter.step_start(2, self.TOTAL_STEPS, labels[1])

            # total audio duration, not this chunk's own — the UI shows position-in-audio.
            def _chunk_cb(current: int, total: int, elapsed: float, _dur: float) -> None:
                reporter.chunk(current, total, elapsed, duration_s)

            try:
                transcript = asr_only(
                    job.audio_path,
                    config=job.config,
                    diarization_segments=diarization_segments or None,
                    chunk_callback=_chunk_cb,
                )
            except Exception as exc:
                partial: Transcript | None = None
                if isinstance(exc, ChunkProcessingError):
                    partial = exc.partial_transcript
                reporter.error(str(exc), partial)
                return

            reporter.step_complete(2)

            # ── Step 3: Paragraph assembly ───────────────────────────────
            reporter.step_start(3, self.TOTAL_STEPS, labels[2])
            paragraphs = assemble_paragraphs(transcript.segments)
            reporter.step_complete(3)

            # ── Metadata — delegated to MetadataCollector ─────────────────
            processing_time = time.time() - processing_start if processing_start else 0.0
            metadata = MetadataCollector().collect(
                original_filename=job.original_filename,
                asr_model=job.config.asr_model,
                duration_s=duration_s,
                processing_time=processing_time,
            )

            reporter.done(transcript, paragraphs, metadata)

        except Exception as exc:
            reporter.error(str(exc), None)

        finally:
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
