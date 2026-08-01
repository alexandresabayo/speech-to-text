"""ASR module for real transcription using transformers pipeline.

Uses Whisper models from Hugging Face via transformers pipeline.
Models are loaded from local cache directory.

Per ADR-0010: Pipeline is created fresh for each transcription and explicitly
unloaded afterwards to free GPU memory.  The acquire/release lifecycle is now
encapsulated in backend.gpu_pipeline.managed_asr_pipeline — this module no longer
contains the pipeline_owned flag or the gc.collect() / cuda.empty_cache() calls.
"""

import os
from pathlib import Path
from typing import Any, Optional, Callable

import numpy as np
import torch

# Audio I/O
from backend.audio_io import load_audio

# Paragraph assembly
from backend.paragraph_assembler import assemble_paragraphs  # noqa: F401

# Model IDs
from backend.model_registry import ASR_MODEL_DEFAULT


class ChunkProcessingError(RuntimeError):
    """Exception raised when chunk processing fails, containing partial transcript."""
    def __init__(self, message: str, partial_transcript: Any):
        super().__init__(message)
        self.partial_transcript = partial_transcript


import sys
import types
import importlib.util

# torchcodec fails to load due to FFmpeg/libstdc++ incompatibility on this system.
if "torchcodec" not in sys.modules:
    mod = types.ModuleType("torchcodec")
    mod.__spec__ = importlib.util.spec_from_loader("torchcodec", loader=None)

    decoders = types.ModuleType("torchcodec.decoders")
    class AudioDecoder: pass
    decoders.AudioDecoder = AudioDecoder

    mod.decoders = decoders
    sys.modules["torchcodec"] = mod
    sys.modules["torchcodec.decoders"] = decoders

# Default model — can be overridden per-call via the model_id argument
ASR_MODEL_ID = ASR_MODEL_DEFAULT

AUDIO_DIR = os.environ.get("AUDIO_DIR", "data/audio")


def build_pipeline(model_id: str = ASR_MODEL_ID) -> Any:
    """Create and return a fresh ASR pipeline for the given model.

    Loads model from local cache directory (HF_HOME or data/models/hub).
    Requires GPU — raises RuntimeError if CUDA is not available.

    Per ADR-0010, pipeline is NOT cached.  Use managed_asr_pipeline() to
    ensure it is unloaded after use.

    Args:
        model_id: HuggingFace model identifier.  Defaults to ASR_MODEL_ID.

    Returns:
        A transformers automatic-speech-recognition pipeline.

    Raises:
        RuntimeError: If CUDA/GPU is not available.
    """
    from transformers import pipeline

    if not torch.cuda.is_available():
        raise RuntimeError(
            "GPU/CUDA is required for ASR transcription. "
            "CPU fallback is not supported. Please ensure CUDA is available."
        )

    cache_dir = os.environ.get("HF_HOME") or "data/models/hub"

    return pipeline(
        "automatic-speech-recognition",
        model=model_id,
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

    # ASR word timestamps can fall in small gaps between diarization turns
    # (different VAD boundaries); attribute to the nearest turn instead of
    # defaulting everyone in a gap to SPEAKER_00.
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

    Note: This is a standalone entry point for combined diarization+ASR.
    The live request path (api/pipeline.py) calls diarize() and asr_only()
    separately rather than this combined function.

    Per ADR-0010: pipeline lifecycle is managed by managed_asr_pipeline —
    created fresh if not provided, unloaded when done.
    """
    from backend.models import JobConfiguration, Segment, Transcript
    from backend.gpu_pipeline import managed_asr_pipeline

    if config is None:
        config = JobConfiguration(asr_model=ASR_MODEL_ID, language="english", num_speakers=1)

    diarization_segments = []
    if config.num_speakers > 1:
        try:
            from backend.diarization import diarize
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

    segment_models: list[Segment] = []
    array, sr = load_audio(audio_path)

    chunk_length_s = 30
    chunk_samples = chunk_length_s * sr

    with managed_asr_pipeline(config.asr_model, existing=pipeline) as pipe:
        for chunk_start in range(0, len(array), chunk_samples):
            chunk_end = min(chunk_start + chunk_samples, len(array))
            chunk_array = array[chunk_start:chunk_end]
            offset_s = chunk_start / sr
            chunk_duration_s = (chunk_end - chunk_start) / sr

            result = pipe(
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


def asr_only(
    audio_path: str | Path,
    config: "JobConfiguration | None" = None,
    pipeline: Any = None,
    diarization_segments: Optional[list[tuple[float, float, str]]] = None,
    chunk_callback: Optional[Callable[[int, int, float, float], None]] = None
) -> "Transcript":
    """Run ASR only with optional pre-computed diarization segments.

    Per ADR-0010: pipeline lifecycle is managed by managed_asr_pipeline —
    created fresh if not provided, unloaded when done.  ChunkProcessingError
    is raised (and GPU memory is still freed) on per-chunk failures.
    """
    from backend.models import JobConfiguration, Segment, Transcript
    from backend.gpu_pipeline import managed_asr_pipeline
    from math import ceil

    if config is None:
        config = JobConfiguration(asr_model=ASR_MODEL_ID, language="english", num_speakers=1)

    if diarization_segments is None:
        diarization_segments = []

    array, sr = load_audio(audio_path)

    chunk_length_s = 30
    chunk_samples = chunk_length_s * sr
    total_chunks = ceil(len(array) / chunk_samples)
    audio_duration = len(array) / sr
    segment_models: list[Segment] = []

    with managed_asr_pipeline(config.asr_model, existing=pipeline) as pipe:
        for chunk_idx, chunk_start in enumerate(range(0, len(array), chunk_samples)):
            chunk_end = min(chunk_start + chunk_samples, len(array))
            chunk_array = array[chunk_start:chunk_end]
            offset_s = chunk_start / sr
            chunk_duration_s = (chunk_end - chunk_start) / sr

            try:
                result = pipe(
                    {"array": chunk_array, "sampling_rate": sr},
                    generate_kwargs={"language": config.language, "task": "transcribe"},
                    return_timestamps=True,
                    batch_size=16,
                )
            except Exception as e:
                # ChunkProcessingError propagates through the context manager's
                # finally block, ensuring the pipeline is still unloaded.
                raise ChunkProcessingError(
                    f"Chunk {chunk_idx} processing failed: {e}",
                    Transcript(segments=segment_models),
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
