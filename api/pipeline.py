"""pipeline - TranscriptionPipeline and ProgressReporter.

Extracts the orchestration logic that previously lived inside the private
_process_job_with_sse helper in main.py. Separating it here means:

  - The pipeline can be exercised in tests with a RecordingProgressReporter
    (no GPU, no HTTP server, no queue required).
  - main.py's upload() handler only knows about HTTP concerns; it creates a
    QueueProgressReporter and calls pipeline.run() — nothing else.
  - The untyped SSE dict protocol is replaced by a typed Protocol, so a
    field rename is caught by the type checker rather than silently breaking
    the frontend.

Usage in tests::

    recorder = RecordingProgressReporter()
    pipeline = TranscriptionPipeline()
    pipeline.run(fake_job, recorder)
    assert recorder.done_called
    assert recorder.step_labels == ["Speaker detection", "Transcribing", "Assembling transcript"]
"""

import gc
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import torch

from api.models import JobConfiguration, Paragraph, Transcript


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
    """Typed sink for pipeline progress events.

    Implement this interface to connect TranscriptionPipeline to any output
    channel: SSE queue (production), recording list (tests), stdout (CLI).
    """

    def step_start(self, step: int, total: int, label: str) -> None:
        """Called when a numbered processing step begins."""
        ...

    def step_complete(self, step: int) -> None:
        """Called when a numbered processing step finishes successfully."""
        ...

    def chunk(self, current: int, total: int, elapsed: float, duration: float) -> None:
        """Called after each audio chunk is transcribed.

        Args:
            current: 0-based chunk index just completed
            total: Total number of chunks
            elapsed: Audio position at start of this chunk (seconds)
            duration: Total audio duration (seconds)
        """
        ...

    def done(
        self,
        transcript: Transcript,
        paragraphs: list[Paragraph],
        metadata: dict,
    ) -> None:
        """Called on successful completion with final results."""
        ...

    def error(self, message: str, partial: Transcript | None) -> None:
        """Called on any unrecoverable failure.

        Args:
            message: Human-readable error description
            partial: Partially assembled transcript if available, else None
        """
        ...


# ── Recording reporter (for tests) ───────────────────────────────────────────

class RecordingProgressReporter:
    """Captures all pipeline events into lists for assertion in tests.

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
    if num_speakers > 1:
        return ["Speaker detection", "Transcribing", "Assembling transcript"]
    return ["Analyzing audio", "Transcribing", "Assembling transcript"]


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

        Args:
            job: Input job specifying audio, config, and display metadata
            reporter: Receives all progress and result events
        """
        from api.audio_io import audio_duration as get_duration
        from api.asr import ChunkProcessingError, asr_only
        from api.diarization import diarize
        from api.paragraph_assembler import assemble_paragraphs

        labels = _step_labels(job.config.num_speakers)
        processing_start: float | None = None

        try:
            # Read duration cheaply — no sample loading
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
                    reporter.error(f"Diarization failed: {exc}", None)
                    return

            reporter.step_complete(1)

            # ── Step 2: ASR ──────────────────────────────────────────────
            reporter.step_start(2, self.TOTAL_STEPS, labels[1])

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

            # ── Metadata ─────────────────────────────────────────────────
            processing_time = time.time() - processing_start if processing_start else 0.0

            gpu_device_name: str | None = None
            gpu_peak_vram: float | None = None
            if torch.cuda.is_available():
                try:
                    gpu_device_name = torch.cuda.get_device_name(0)
                    gpu_peak_vram = round(torch.cuda.max_memory_allocated() / 1e9, 2)
                except Exception:
                    pass

            metadata = {
                "filename": job.original_filename,
                "model": job.config.asr_model,
                "duration": round(duration_s, 2),
                "processing_time": round(processing_time, 2),
                "gpu": {
                    "device_name": gpu_device_name,
                    "peak_vram_gb": gpu_peak_vram,
                },
            }

            reporter.done(transcript, paragraphs, metadata)

        except Exception as exc:
            reporter.error(str(exc), None)

        finally:
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
