"""audio_io - Canonical audio loading for the transcription pipeline.

Single source of truth replacing the duplicated load_audio that previously
existed independently in asr.py and diarization.py. The two copies had
diverged: asr.py checked for empty arrays, diarization.py did not.
"""

from pathlib import Path

import numpy as np
import soundfile as sf


def load_audio(path: str | Path) -> tuple[np.ndarray, int]:
    """Load audio file to a mono float32 numpy array.

    Args:
        path: Path to audio file (WAV, FLAC, OGG, etc.)

    Returns:
        Tuple of (audio_array, sample_rate)

    Raises:
        ValueError: If the file cannot be read, is not valid audio, or is empty
    """
    path = Path(path)
    try:
        array, sr = sf.read(str(path), dtype="float32", always_2d=False)
    except Exception as e:
        raise ValueError(f"Error reading audio file '{path}': {e}")

    if array.ndim == 2:
        array = array.mean(axis=1)  # stereo → mono

    if len(array) == 0:
        raise ValueError(f"Audio file '{path}' contains no samples")

    return array, int(sr)


def audio_duration(path: str | Path) -> float:
    """Return the duration of an audio file in seconds without loading samples.

    Uses soundfile metadata only — no array allocation.

    Args:
        path: Path to audio file

    Returns:
        Duration in seconds

    Raises:
        ValueError: If the file cannot be opened
    """
    path = Path(path)
    try:
        with sf.SoundFile(str(path)) as f:
            return f.frames / f.samplerate
    except Exception as e:
        raise ValueError(f"Error reading audio metadata from '{path}': {e}")
