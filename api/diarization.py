"""Speaker diarization module using pyannote.

Uses pyannote/speaker-diarization-3.1 model (ADR-0007) to detect
speaker segments in audio files.

Per ADR-0010: Pipeline is created fresh for each diarization and explicitly
unloaded afterwards to free GPU memory.
"""

import gc
import os
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
import torch

# Diarization model configuration (ADR-0007)
DIARIZATION_MODEL_ID = "pyannote/speaker-diarization-3.1"


def load_audio(path: str | Path) -> tuple[np.ndarray, int]:
    """Load audio file to a mono float32 numpy array.
    
    Args:
        path: Path to audio file
        
    Returns:
        Tuple of (audio_array, sample_rate)
    """
    path = Path(path)
    array, sr = sf.read(str(path), dtype="float32", always_2d=False)
    
    if array.ndim == 2:
        array = array.mean(axis=1)  # Convert stereo to mono
    
    return array, int(sr)


def build_diarization_pipeline() -> Any:
    """Create and return a fresh diarization pipeline.
    
    Loads pyannote model from local cache directory (HF_HOME or data/models/hub).
    Requires GPU - will raise RuntimeError if CUDA is not available.
    
    Per ADR-0010, pipeline is NOT cached. Each call creates a fresh
    pipeline that will be explicitly unloaded after use.
    
    Returns:
        A pyannote pipeline for speaker diarization
        
    Raises:
        RuntimeError: If CUDA/GPU is not available
    """
    # Import here to avoid import errors when pyannote is not installed
    # This allows tests to mock the import
    try:
        from pyannote.audio import Pipeline
    except ImportError:
        raise RuntimeError(
            "pyannote.audio is not installed. "
            "Install with: pip install pyannote.audio"
        )
    
    if not torch.cuda.is_available():
        raise RuntimeError(
            "GPU/CUDA is required for speaker diarization. "
            "CPU fallback is not supported. Please ensure CUDA is available."
        )
    
    cache_dir = os.environ.get("HF_HOME")
    if not cache_dir:
        cache_dir = "data/models/hub"
    
    pipeline = Pipeline.from_pretrained(
        DIARIZATION_MODEL_ID,
        cache_dir=cache_dir,
    )
    # Move pipeline to GPU - pyannote 4.0+ loads on CPU by default
    pipeline = pipeline.to(torch.device("cuda"))
    return pipeline


def _extract_diarization_segments(diarization_output: Any) -> list[tuple[float, float, str]]:
    """Extract speaker segments from pyannote diarization output.
    
    Handles different pyannote version output formats.
    
    Args:
        diarization_output: Output from pyannote pipeline
        
    Returns:
        List of (start, end, speaker_label) tuples
    """
    # Unwrap DiarizeOutput container (pyannote 3.1+)
    # The Annotation lives at .speaker_diarization in newer versions
    # Older builds returned the Annotation directly
    annotation = getattr(
        diarization_output,
        "speaker_diarization",  # 3.1+
        getattr(diarization_output, "annotation", diarization_output),  # fallback
    )
    
    segments = []
    for turn, _, speaker_label in annotation.itertracks(yield_label=True):
        segments.append((float(turn.start), float(turn.end), str(speaker_label)))
    
    return segments


def diarize(
    audio_path: str | Path,
    num_speakers: int = 2,
    pipeline: Any = None,
) -> "Transcript":
    """Run speaker diarization on audio file.
    
    Detects speaker segments and returns a Transcript with segments
    attributed to different speakers (SPEAKER_00, SPEAKER_01, etc.).
    
    Per ADR-0010: Pipeline is created fresh for each call (if not provided)
    and explicitly unloaded after diarization to free GPU memory.
    
    Args:
        audio_path: Path to audio file
        num_speakers: Maximum number of expected speakers
        pipeline: Optional pyannote pipeline. If provided, caller is responsible
            for unloading it. If None, we create and unload automatically.
    
    Returns:
        Transcript model with segments attributed to different speakers.
        Note: text fields are empty and should be filled by ASR.
    """
    # Track whether we created the pipeline (so we know whether to unload it)
    pipeline_owned = False
    if pipeline is None:
        pipeline = build_diarization_pipeline()
        pipeline_owned = True
    
    try:
        # Load audio
        audio_array, sr = load_audio(audio_path)
        
        # Run diarization
        # Pass waveform as dict. pyannote 4.0+ expects (channel, time) float32 tensor.
        # Use contiguous memory and explicit float32 for compatibility with pyannote 4.0+
        waveform = torch.from_numpy(audio_array).contiguous().float().unsqueeze(0)  # (1, T)
        
        # Set number of speakers if method available
        if hasattr(pipeline, 'set_num_speakers'):
            pipeline.set_num_speakers(num_speakers)
        
        diarization_output = pipeline({"waveform": waveform, "sample_rate": sr})
        
        # Extract segments with speaker labels
        segments_list = _extract_diarization_segments(diarization_output)
        
        # Build Transcript from segments
        from api.models import Segment, Transcript
        
        transcript_segments = []
        for start, end, speaker_label in segments_list:
            transcript_segments.append(
                Segment(
                    start=start,
                    end=end,
                    text="",  # Text will be filled by ASR
                    speaker=speaker_label,  # pyannote already returns SPEAKER_00, etc.
                )
            )
        
        return Transcript(segments=transcript_segments)
        
    finally:
        # Clean up waveform tensor
        if 'waveform' in locals():
            del waveform
        
        # Unload pipeline to free GPU memory (ADR-0010)
        # Only unload if we created it; if caller provided it, they manage lifecycle
        if pipeline_owned and pipeline is not None:
            del pipeline
            gc.collect()
            torch.cuda.empty_cache()
