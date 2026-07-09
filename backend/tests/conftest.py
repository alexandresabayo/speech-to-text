# Pytest configuration for API tests
import pytest
import os
import shutil
from pathlib import Path

# Register custom marks
def pytest_configure(config):
    config.addinivalue_line(
        "markers", "integration: mark test as integration test (runs with real models on GPU)"
    )


@pytest.fixture(scope="session", autouse=True)
def temp_audio_dir(tmp_path_factory):
    """
    Session-scoped fixture that redirects AUDIO_DIR to a temp directory.
    Copies existing test fixture files to temp dir for tests that need them.
    All test-uploaded files go to temp dir and are auto-deleted after session.
    """
    import sys
    import importlib
    
    # Create temp directory for audio files
    temp_dir = tmp_path_factory.mktemp("audio")
    
    # Copy existing test fixture files that tests expect to find
    fixture_files = [
        "test_short.wav",
        "test.wav", 
        "test_multi_speaker.wav",
        "test_single_speaker.wav",
        "test_invalid.wav",
        "test_audio.wav"
    ]
    
    source_dir = Path("data/audio")
    for fixture in fixture_files:
        source = source_dir / fixture
        if source.exists():
            shutil.copy2(source, temp_dir / fixture)
    
    # Save original env
    real_audio_dir = os.environ.get("AUDIO_DIR", "data/audio")
    
    # Set new env var
    os.environ["AUDIO_DIR"] = str(temp_dir)
    
    # Reload modules that have AUDIO_DIR to pick up new env var
    modules_to_reload = ['api.main', 'api.asr']
    for mod_name in modules_to_reload:
        if mod_name in sys.modules:
            importlib.reload(sys.modules[mod_name])
    
    # After session, restore original env var
    # (temp_dir auto-deleted by pytest)
    yield
    
    os.environ["AUDIO_DIR"] = real_audio_dir
    
    # Reload modules again to restore original behavior
    for mod_name in modules_to_reload:
        if mod_name in sys.modules:
            importlib.reload(sys.modules[mod_name])
