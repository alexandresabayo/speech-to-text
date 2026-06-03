"""ASR module for real transcription using transformers pipeline.

Uses Whisper models from Hugging Face via transformers pipeline.
Models are loaded from local cache directory.

Per ADR-0010: Pipeline is created fresh for each transcription and explicitly
unloaded afterwards to free GPU memory. This ensures VRAM is released back
to the system after each transcription in a single-user desktop environment.
"""

import gc
import os
from pathlib import Path
from typing import Any, Optional, Callable

import numpy as np
import torch

# Canonical audio loading (Candidate 4 — was duplicated here and in diarization.py)
from api.audio_io import load_audio  # noqa: F401 — re-exported for backward compat

# Paragraph assembly extracted to its own module (Candidate 3)
# Re-exported here so existing `from api.asr import assemble_paragraphs` imports keep working.
from api.paragraph_assembler import assemble_paragraphs  # noqa: F401


class ChunkProcessingError(RuntimeError):
    """Exception raised when chunk processing fails, containing partial transcript."""
    def __init__(self, message: str, partial_transcript: Any):
        super().__init__(message)
        self.partial_transcript = partial_transcript


import sys
import types
import importlib.util

# torchcodec fails to load due to FFmpeg/libstdc++ incompatibility on this system.
# transformers' ASR pipeline imports it during preprocessing even though we don't
# use it — and raises RuntimeError instead of the ImportError transformers expects,
# so the error isn't caught gracefully. Stub it out to satisfy the import and the
# isinstance(inputs, torchcodec.decoders.AudioDecoder) check that follows.
if "torchcodec" not in sys.modules:
    mod = types.ModuleType("torchcodec")
    mod.__spec__ = importlib.util.spec_from_loader("torchcodec", loader=None)

    decoders = types.ModuleType("torchcodec.decoders")
    class AudioDecoder: pass
    decoders.AudioDecoder = AudioDecoder

    mod.decoders = decoders
    sys.modules["torchcodec"] = mod
    sys.modules["torchcodec.decoders"] = decoders

# Model configuration - using Whisper Large V3 Turbo as default
ASR_MODEL_ID = "openai/whisper-large-v3-turbo"

# Audio directory - resolved at runtime to avoid permission errors in tests
AUDIO_DIR = os.environ.get("AUDIO_DIR", "data/audio")


def build_pipeline() -> Any:
    """Create and return a fresh ASR pipeline.

    Loads model from local cache directory (HF_HOME or data/models/hub).
    Requires GPU - will raise RuntimeError if CUDA is not available.

    Note: Per ADR-0010, pipeline is NOT cached. Each call creates a fresh
    pipeline that will be explicitly unloaded after use to free GPU memory.

    Returns:
        A transformers pipeline for automatic-speech-recognition

    Raises:
        RuntimeError: If CUDA/GPU is not available
    """
    import torch
    from transformers import pipeline

    if not torch.cuda.is_available():
        raise RuntimeError(
            "GPU/CUDA is required for ASR transcription. "
            "CPU fallback is not supported. Please ensure CUDA is available."
        )

    cache_dir = os.environ.get("HF_HOME")
    if not cache_dir:
        cache_dir = "data/models/hub"

    return pipeline(
        "automatic-speech-recognition",
        model=ASR_MODEL_ID,
        torch_dtype="float16",
        device=0,
        model_kwargs={"cache_dir": cache_dir, "attn_implementation": "sdpa"},
    )


def _get_speaker_for_timestamp(
    timestamp: float,
    diarization_segments: list[tuple[float, float, str]]
) -> str:
    """Get speaker label for a given timestamp from diarization segments."""
    if not diarization_segments:
        return "SPEAKER_00"

    for start, end, speaker in diarization_segments:
        if start <= timestamp < end:
            return speaker

    # Fall back to closest segment
    closest_speaker = "SPEAKER_00"
    closest_dist = float('inf')
    for start, end, speaker in diarization_segments:
        dist = min(abs(timestamp - start), abs(timestamp - end))
        if dist < closest_dist:
            closest_dist = dist
            closest_speaker = speaker

    return closest_speaker


def transcribe_with_diarization(
    audio_path: str | Path,
    config: "JobConfiguration | None" = None,
    pipeline: Any = None
) -> "Transcript":
    """Transcribe audio file with diarization and return Transcript domain model.

    This is the main entry point that runs diarization (if needed) followed by ASR.
    For two-phase processing (show diarization results first), use diarize() then asr_only().

    Per ADR-0010: Pipeline is created fresh for each call (if not provided)
    and explicitly unloaded after transcription to free GPU memory.
    """
    from api.models import JobConfiguration, Segment, Transcript

    pipeline_owned = False
    if pipeline is None:
        pipeline = build_pipeline()
        pipeline_owned = True

    if config is None:
        config = JobConfiguration(asr_model="", language="english", num_speakers=1)

    diarization_segments = []
    if config.num_speakers > 1:
        try:
            from api.diarization import diarize
            diarization_result = diarize(audio_path, num_speakers=config.num_speakers)
            diarization_segments = [
                (seg.start, seg.end, seg.speaker)
                for seg in diarization_result.segments
            ]
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(
                f"Speaker diarization failed, falling back to single speaker: {e}"
            )
            diarization_segments = []

    try:
        array, sr = load_audio(audio_path)

        chunk_length_s = 30
        chunk_samples = chunk_length_s * sr
        segment_models: list[Segment] = []

        for chunk_start in range(0, len(array), chunk_samples):
            chunk_end = min(chunk_start + chunk_samples, len(array))
            chunk_array = array[chunk_start:chunk_end]
            offset_s = chunk_start / sr
            chunk_duration_s = (chunk_end - chunk_start) / sr

            result = pipeline(
                {"array": chunk_array, "sampling_rate": sr},
                generate_kwargs={"language": config.language, "task": "transcribe"},
                return_timestamps=True,
                batch_size=16,
            )

            for wc in result.get("chunks", []):
                timestamp = wc.get("timestamp", (None, None))
                text = wc.get("text", "").strip()
                if not text:
                    continue

                start = (timestamp[0] + offset_s) if timestamp[0] is not None else offset_s
                if timestamp[1] is not None:
                    end = timestamp[1] + offset_s
                elif timestamp[0] is not None:
                    end = min(offset_s + chunk_duration_s, start + 5.0)
                else:
                    end = offset_s

                speaker = (
                    _get_speaker_for_timestamp(start, diarization_segments)
                    if diarization_segments
                    else "SPEAKER_00"
                )

                segment_models.append(
                    Segment(start=float(start), end=float(end), text=text, speaker=speaker)
                )

        return Transcript(segments=segment_models)
    finally:
        if pipeline_owned and pipeline is not None:
            del pipeline
            gc.collect()
            torch.cuda.empty_cache()


def asr_only(
    audio_path: str | Path,
    config: "JobConfiguration | None" = None,
    pipeline: Any = None,
    diarization_segments: Optional[list[tuple[float, float, str]]] = None,
    chunk_callback: Optional[Callable[[int, int, float, float], None]] = None
) -> "Transcript":
    """Run ASR only on audio file with optional pre-computed diarization segments.

    Use this for two-phase processing: first run diarize(), display results,
    then run asr_only() with the diarization segments.

    Per ADR-0010: Pipeline is created fresh for each call (if not provided)
    and explicitly unloaded after transcription to free GPU memory.
    """
    from api.models import JobConfiguration, Segment, Transcript
    from math import ceil

    pipeline_owned = False
    if pipeline is None:
        pipeline = build_pipeline()
        pipeline_owned = True

    if config is None:
        config = JobConfiguration(asr_model="", language="english", num_speakers=1)

    if diarization_segments is None:
        diarization_segments = []

    try:
        array, sr = load_audio(audio_path)

        chunk_length_s = 30
        chunk_samples = chunk_length_s * sr
        total_chunks = ceil(len(array) / chunk_samples)
        audio_duration = len(array) / sr
        segment_models: list[Segment] = []

        for chunk_idx, chunk_start in enumerate(range(0, len(array), chunk_samples)):
            chunk_end = min(chunk_start + chunk_samples, len(array))
            chunk_array = array[chunk_start:chunk_end]
            offset_s = chunk_start / sr
            chunk_duration_s = (chunk_end - chunk_start) / sr

            try:
                result = pipeline(
                    {"array": chunk_array, "sampling_rate": sr},
                    generate_kwargs={"language": config.language, "task": "transcribe"},
                    return_timestamps=True,
                    batch_size=16,
                )
            except Exception as e:
                partial_transcript = Transcript(segments=segment_models)
                raise ChunkProcessingError(
                    f"Chunk {chunk_idx} processing failed: {e}",
                    partial_transcript
                )

            if chunk_callback is not None:
                chunk_callback(chunk_idx, total_chunks, offset_s, audio_duration)

            for wc in result.get("chunks", []):
                timestamp = wc.get("timestamp", (None, None))
                text = wc.get("text", "").strip()
                if not text:
                    continue

                start = (timestamp[0] + offset_s) if timestamp[0] is not None else offset_s
                if timestamp[1] is not None:
                    end = timestamp[1] + offset_s
                elif timestamp[0] is not None:
                    end = min(offset_s + chunk_duration_s, start + 5.0)
                else:
                    end = offset_s

                speaker = (
                    _get_speaker_for_timestamp(start, diarization_segments)
                    if diarization_segments
                    else "SPEAKER_00"
                )

                segment_models.append(
                    Segment(start=float(start), end=float(end), text=text, speaker=speaker)
                )

        return Transcript(segments=segment_models)
    finally:
        if pipeline_owned and pipeline is not None:
            del pipeline
            gc.collect()
            torch.cuda.empty_cache()


# Backward compatibility alias
transcribe = transcribe_with_diarization
