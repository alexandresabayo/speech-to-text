"""Tests for audio file validation."""

import pytest
import tempfile
from pathlib import Path


def test_validate_audio_file_rejects_invalid_wav_content():
    """_validate_audio_file returns False for file with .wav extension but invalid content."""
    from api.main import _validate_audio_file
    
    # Use a known invalid file (ASCII text with .wav extension)
    invalid_file = "data/audio/test_invalid.wav"
    # This file is ASCII text, not a real WAV file
    assert _validate_audio_file(invalid_file) is False


def test_validate_audio_file_accepts_valid_wav():
    """_validate_audio_file returns True for a valid WAV file."""
    from api.main import _validate_audio_file
    
    # Use the known valid WAV file from data/audio/
    valid_file = "data/audio/25778258-6060-4acc-9892-433ddb0e196a.wav"
    assert _validate_audio_file(valid_file) is True


def test_validate_audio_file_rejects_empty_file():
    """_validate_audio_file returns False for empty file."""
    from api.main import _validate_audio_file
    import tempfile
    
    # Create a temporary empty .wav file
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        temp_path = f.name
    
    try:
        assert _validate_audio_file(temp_path) is False
    finally:
        Path(temp_path).unlink(missing_ok=True)


def test_validate_audio_file_rejects_non_audio_extension():
    """_validate_audio_file returns False for non-audio file extension."""
    from api.main import _validate_audio_file
    import tempfile
    
    # Create a temporary .txt file with audio content
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
        f.write(b"fake audio data")
        temp_path = f.name
    
    try:
        assert _validate_audio_file(temp_path) is False
    finally:
        Path(temp_path).unlink(missing_ok=True)


def test_validate_audio_file_rejects_nonexistent_file():
    """_validate_audio_file returns False for non-existent file."""
    from api.main import _validate_audio_file
    
    assert _validate_audio_file("/nonexistent/path/test.wav") is False
