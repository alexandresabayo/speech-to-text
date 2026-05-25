"""ASR module for real transcription using transformers pipeline.

Uses Whisper models from Hugging Face via transformers pipeline.
Models are loaded from local cache directory.
"""

import os
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

# Model configuration - using Whisper Large V3 Turbo as default
ASR_MODEL_ID = "openai/whisper-large-v3-turbo"

# Audio directory - resolved at runtime to avoid permission errors in tests
AUDIO_DIR = os.environ.get("AUDIO_DIR", "data/audio")

# Module-level cache for the ASR pipeline (lazy-loaded, shared across all calls)
_pipeline_cache = None


def clear_pipeline_cache() -> None:
    """Clear the cached ASR pipeline. Useful for testing to ensure fresh state."""
    global _pipeline_cache
    _pipeline_cache = None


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
    """Create and return the default ASR pipeline.
    
    Loads model from local cache directory (HF_HOME or data/models/hub).
    Requires GPU - will raise RuntimeError if CUDA is not available.
    
    The pipeline is cached at module level, so subsequent calls return the same instance.
    
    Returns:
        A transformers pipeline for automatic-speech-recognition
        
    Raises:
        RuntimeError: If CUDA/GPU is not available
    """
    global _pipeline_cache
    
    if _pipeline_cache is not None:
        return _pipeline_cache
    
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
    
    _pipeline_cache = pipeline(
        "automatic-speech-recognition",
        model=ASR_MODEL_ID,
        torch_dtype="float16",
        device=0,  # Always use GPU
        model_kwargs={"cache_dir": cache_dir, "attn_implementation": "sdpa"},
    )
    
    return _pipeline_cache


def transcribe(audio_path: str | Path, pipeline: Any = None) -> dict[str, Any]:
    """Transcribe audio file and return transcript with single speaker.
    
    Args:
        audio_path: Path to audio file
        pipeline: Optional transformers pipeline. If None, uses cached default.
        
    Returns:
        Transcript dictionary with structure:
        {
            "segments": [
                {
                    "start": float,
                    "end": float,
                    "text": str,
                    "speaker": "SPEAKER_00"
                },
                ...
            ]
        }
    """
    if pipeline is None:
        pipeline = build_pipeline()
    
    # Load audio
    array, sr = load_audio(audio_path)
    
    # Chunk parameters (30-second chunks like prototype)
    chunk_length_s = 30
    chunk_samples = chunk_length_s * sr
    
    # Build transcript with single speaker (SPEAKER_00)
    segments = []
    
    # Process in chunks to reduce memory footprint
    segments = []
    for chunk_start in range(0, len(array), chunk_samples):
        chunk_end = min(chunk_start + chunk_samples, len(array))
        chunk_array = array[chunk_start:chunk_end]
        offset_s = chunk_start / sr
        chunk_duration_s = (chunk_end - chunk_start) / sr
        
        # Run ASR on this chunk - use sentence-level timestamps
        result = pipeline(
            {"array": chunk_array, "sampling_rate": sr},
            generate_kwargs={
                "language": "english",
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
            
            segments.append({
                "start": float(start),
                "end": float(end),
                "text": text,
                "speaker": "SPEAKER_00",
            })
    
    # Clear pipeline cache to free GPU memory after transcription
    clear_pipeline_cache()
    
    return {"segments": segments}
