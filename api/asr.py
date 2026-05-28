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
import soundfile as sf
import torch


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


def load_audio(path: str | Path) -> tuple[np.ndarray, int]:
    """Load audio file to a mono float32 numpy array.
    
    Args:
        path: Path to audio file (WAV, FLAC, OGG, etc.)
        
    Returns:
        Tuple of (audio_array, sample_rate)
        
    Raises:
        ValueError: If file cannot be read or is invalid
    """
    path = Path(path)
    try:
        array, sr = sf.read(str(path), dtype="float32", always_2d=False)
    except Exception as e:
        raise ValueError(f"Error reading audio file '{path}': {e}")
    
    if array.ndim == 2:
        array = array.mean(axis=1)  # Convert stereo to mono
    
    if len(array) == 0:
        raise ValueError(f"Audio file '{path}' contains no samples")
    
    return array, int(sr)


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
    
    # Ensure GPU is available
    if not torch.cuda.is_available():
        raise RuntimeError(
            "GPU/CUDA is required for ASR transcription. "
            "CPU fallback is not supported. Please ensure CUDA is available."
        )
    
    # Determine cache directory
    cache_dir = os.environ.get("HF_HOME")
    if not cache_dir:
        cache_dir = "data/models/hub"
    
    return pipeline(
        "automatic-speech-recognition",
        model=ASR_MODEL_ID,
        torch_dtype="float16",
        device=0,  # Always use GPU
        model_kwargs={"cache_dir": cache_dir, "attn_implementation": "sdpa"},
    )


def _get_speaker_for_timestamp(
    timestamp: float,
    diarization_segments: list[tuple[float, float, str]]
) -> str:
    """Get speaker label for a given timestamp from diarization segments.
    
    Args:
        timestamp: The timestamp to look up (in seconds)
        diarization_segments: List of (start, end, speaker) tuples sorted by start time
        
    Returns:
        Speaker label for the timestamp, or "SPEAKER_00" as fallback
    """
    if not diarization_segments:
        return "SPEAKER_00"
    
    # Find the segment that contains this timestamp
    for start, end, speaker in diarization_segments:
        if start <= timestamp < end:
            return speaker
        # If timestamp is exactly at a boundary, check if it's the start of next segment
        if timestamp == end and start < end:
            # Check next segment
            continue
    
    # If not found in any segment, find the closest segment
    # This handles edge cases where timestamps are at boundaries
    closest_speaker = "SPEAKER_00"
    closest_dist = float('inf')
    
    for start, end, speaker in diarization_segments:
        # Distance to segment start
        dist_to_start = abs(timestamp - start)
        # Distance to segment end
        dist_to_end = abs(timestamp - end)
        min_dist = min(dist_to_start, dist_to_end)
        
        if min_dist < closest_dist:
            closest_dist = min_dist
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
    
    Args:
        audio_path: Path to audio file
        config: Job configuration. If None, uses defaults (language="english", num_speakers=1).
        pipeline: Optional transformers pipeline. If provided, caller is responsible
            for unloading it. If None, we create and unload automatically.
        
    Returns:
        Transcript model with segments attributed to speakers
    """
    from api.models import JobConfiguration, Segment, Transcript
    
    # Track whether we created the pipeline (so we know whether to unload it)
    pipeline_owned = False
    if pipeline is None:
        pipeline = build_pipeline()
        pipeline_owned = True
    
    # Use config if provided, otherwise defaults
    if config is None:
        config = JobConfiguration(asr_model="", language="english", num_speakers=1)
    
    # Try to run diarization if multiple speakers are expected
    diarization_segments = []
    if config.num_speakers > 1:
        try:
            from api.diarization import diarize
            diarization_result = diarize(audio_path, num_speakers=config.num_speakers)
            # Extract segments as (start, end, speaker) tuples
            diarization_segments = [
                (seg.start, seg.end, seg.speaker)
                for seg in diarization_result.segments
            ]
        except Exception as e:
            # Diarization failed (e.g., no GPU, pyannote not installed)
            # Log and fall back to single speaker
            import logging
            logging.getLogger(__name__).warning(
                f"Speaker diarization failed, falling back to single speaker: {e}"
            )
            diarization_segments = []
    
    try:
        # Load audio
        array, sr = load_audio(audio_path)
        
        # Chunk parameters (30-second chunks like prototype)
        chunk_length_s = 30
        chunk_samples = chunk_length_s * sr
        
        # Build transcript with speaker labels
        segment_models: list[Segment] = []
        
        for chunk_start in range(0, len(array), chunk_samples):
            chunk_end = min(chunk_start + chunk_samples, len(array))
            chunk_array = array[chunk_start:chunk_end]
            offset_s = chunk_start / sr
            chunk_duration_s = (chunk_end - chunk_start) / sr
            
            # Run ASR on this chunk - use sentence-level timestamps
            result = pipeline(
                {"array": chunk_array, "sampling_rate": sr},
                generate_kwargs={
                    "language": config.language,
                    "task": "transcribe",
                },
                return_timestamps=True,
                batch_size=16,
            )
            
            for wc in result.get("chunks", []):
                timestamp = wc.get("timestamp", (None, None))
                text = wc.get("text", "").strip()
                if not text:
                    continue
                
                # Calculate absolute timestamps
                start = (timestamp[0] + offset_s) if timestamp[0] is not None else offset_s
                # Fix: if end timestamp is missing, use chunk end as upper bound
                if timestamp[1] is not None:
                    end = timestamp[1] + offset_s
                elif timestamp[0] is not None:
                    # Estimate end: use chunk end or start + 1s, whichever is smaller
                    end = min(offset_s + chunk_duration_s, start + 5.0)
                else:
                    end = offset_s
                
                # Determine speaker for this segment
                if diarization_segments:
                    # Use start timestamp to determine speaker
                    speaker = _get_speaker_for_timestamp(start, diarization_segments)
                else:
                    # No diarization available, use single speaker
                    speaker = "SPEAKER_00"
                
                segment_models.append(
                    Segment(
                        start=float(start),
                        end=float(end),
                        text=text,
                        speaker=speaker,
                    )
                )
        
        return Transcript(segments=segment_models)
    finally:
        # Unload pipeline to free GPU memory (ADR-0010)
        # Only unload if we created it; if caller provided it, they manage lifecycle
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
    
    Args:
        audio_path: Path to audio file
        config: Job configuration. If None, uses defaults (language="english", num_speakers=1).
        pipeline: Optional transformers pipeline. If provided, caller is responsible
            for unloading it. If None, we create and unload automatically.
        diarization_segments: Optional pre-computed diarization segments as 
            (start, end, speaker) tuples. If provided, these are used for speaker
            attribution instead of running diarization.
        chunk_callback: Optional callback function called after each chunk is processed.
            Signature: callback(current_chunk: int, total_chunks: int, elapsed: float, duration: float)
            current_chunk is 0-based index, elapsed is audio position at start of chunk (seconds),
            duration is total audio length (seconds).
        
    Returns:
        Transcript model with segments attributed to speakers
    """
    from api.models import JobConfiguration, Segment, Transcript
    from math import ceil
    
    # Track whether we created the pipeline (so we know whether to unload it)
    pipeline_owned = False
    if pipeline is None:
        pipeline = build_pipeline()
        pipeline_owned = True
    
    # Use config if provided, otherwise defaults
    if config is None:
        config = JobConfiguration(asr_model="", language="english", num_speakers=1)
    
    # Use provided diarization segments or empty list
    if diarization_segments is None:
        diarization_segments = []
    
    try:
        # Load audio
        array, sr = load_audio(audio_path)
        
        # Chunk parameters (30-second chunks like prototype)
        chunk_length_s = 30
        chunk_samples = chunk_length_s * sr
        
        # Calculate total chunks
        total_chunks = ceil(len(array) / chunk_samples)
        audio_duration = len(array) / sr
        
        # Build transcript with speaker labels
        segment_models: list[Segment] = []
        
        for chunk_idx, chunk_start in enumerate(range(0, len(array), chunk_samples)):
            chunk_end = min(chunk_start + chunk_samples, len(array))
            chunk_array = array[chunk_start:chunk_end]
            offset_s = chunk_start / sr
            chunk_duration_s = (chunk_end - chunk_start) / sr
            
            try:
                # Run ASR on this chunk - use sentence-level timestamps
                result = pipeline(
                    {"array": chunk_array, "sampling_rate": sr},
                    generate_kwargs={
                        "language": config.language,
                        "task": "transcribe",
                    },
                    return_timestamps=True,
                    batch_size=16,
                )
            except Exception as e:
                # Chunk processing failed - build partial transcript and raise
                partial_transcript = Transcript(segments=segment_models)
                raise ChunkProcessingError(
                    f"Chunk {chunk_idx} processing failed: {e}",
                    partial_transcript
                )
            
            # Emit chunk progress event via callback
            if chunk_callback is not None:
                chunk_callback(chunk_idx, total_chunks, offset_s, audio_duration)
            
            for wc in result.get("chunks", []):
                timestamp = wc.get("timestamp", (None, None))
                text = wc.get("text", "").strip()
                if not text:
                    continue
                
                # Calculate absolute timestamps
                start = (timestamp[0] + offset_s) if timestamp[0] is not None else offset_s
                # Fix: if end timestamp is missing, use chunk end as upper bound
                if timestamp[1] is not None:
                    end = timestamp[1] + offset_s
                elif timestamp[0] is not None:
                    # Estimate end: use chunk end or start + 1s, whichever is smaller
                    end = min(offset_s + chunk_duration_s, start + 5.0)
                else:
                    end = offset_s
                
                # Determine speaker for this segment
                if diarization_segments:
                    # Use start timestamp to determine speaker
                    speaker = _get_speaker_for_timestamp(start, diarization_segments)
                else:
                    # No diarization available, use single speaker
                    speaker = "SPEAKER_00"
                
                segment_models.append(
                    Segment(
                        start=float(start),
                        end=float(end),
                        text=text,
                        speaker=speaker,
                    )
                )
        
        return Transcript(segments=segment_models)
    finally:
        # Unload pipeline to free GPU memory (ADR-0010)
        # Only unload if we created it; if caller provided it, they manage lifecycle
        if pipeline_owned and pipeline is not None:
            del pipeline
            gc.collect()
            torch.cuda.empty_cache()


def assemble_paragraphs(segments: list["Segment"]) -> list["Paragraph"]:
    """Assemble segments into paragraphs for display.
    
    Rules:
    1. New paragraph on speaker change
    2. New paragraph at sentence-ending punctuation after 300s
    3. Forced new paragraph after 600s
    4. Long silence gap (>10s) sets preceded_by_long_silence flag
    """
    from api.models import Paragraph
    
    if not segments:
        return []
    
    sorted_segments = sorted(segments, key=lambda s: s.start)
    paragraphs = []
    current_paragraph = None
    accumulated_duration = 0.0
    SENTENCE_ENDERS = frozenset(".!?")
    PARAGRAPH_EVERY = 300.0
    MAX_PARAGRAPH = 600.0
    LONG_SILENCE_THRESHOLD = 10.0
    
    for i, segment in enumerate(sorted_segments):
        gap = segment.start - sorted_segments[i-1].end if i > 0 else 0.0
        is_long_silence = gap > LONG_SILENCE_THRESHOLD
        speaker_changed = current_paragraph is None or segment.speaker != current_paragraph.speaker
        segment_duration = segment.end - segment.start
        
        if current_paragraph is None:
            current_paragraph = Paragraph(speaker=segment.speaker, start=segment.start, words=[segment.text], preceded_by_long_silence=False)
            accumulated_duration = segment_duration
        elif speaker_changed:
            current_paragraph.preceded_by_long_silence = is_long_silence
            paragraphs.append(current_paragraph)
            current_paragraph = Paragraph(speaker=segment.speaker, start=segment.start, words=[segment.text], preceded_by_long_silence=False)
            accumulated_duration = segment_duration
        elif is_long_silence:
            paragraphs.append(current_paragraph)
            current_paragraph = Paragraph(speaker=segment.speaker, start=segment.start, words=[segment.text], preceded_by_long_silence=True)
            accumulated_duration = segment_duration
        elif accumulated_duration >= MAX_PARAGRAPH:
            paragraphs.append(current_paragraph)
            current_paragraph = Paragraph(speaker=segment.speaker, start=segment.start, words=[segment.text], preceded_by_long_silence=False)
            accumulated_duration = segment_duration
        elif accumulated_duration >= PARAGRAPH_EVERY and segment.text and segment.text[-1] in SENTENCE_ENDERS:
            paragraphs.append(current_paragraph)
            current_paragraph = Paragraph(speaker=segment.speaker, start=segment.start, words=[segment.text], preceded_by_long_silence=False)
            accumulated_duration = segment_duration
        else:
            current_paragraph.words.append(segment.text)
            accumulated_duration += segment_duration
    
    if current_paragraph and current_paragraph.words:
        paragraphs.append(current_paragraph)
    
    return paragraphs


# Backward compatibility: transcribe now delegates to transcribe_with_diarization
transcribe = transcribe_with_diarization
