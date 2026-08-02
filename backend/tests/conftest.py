# Pytest configuration for API tests
import pytest
import os
import shutil
import sys
import importlib
import warnings
from pathlib import Path

# Register custom marks
def pytest_configure(config):
    config.addinivalue_line(
        "markers", "integration: mark test as integration test (runs with real models on GPU)"
    )


# Modules with a module-level `AUDIO_DIR = os.environ.get("AUDIO_DIR", ...)`
# constant that temp_audio_dir needs to keep in sync with the patched env var.
_AUDIO_DIR_MODULES = ["backend.main", "backend.asr"]


def _reload_if_imported(mod_name: str) -> None:
    """Reload mod_name if already imported; warn (don't silently no-op) if not.

    Previously this list said 'api.main' / 'api.asr' -- leftover from before
    the api -> backend package rename -- so the `if mod_name in sys.modules`
    guard always failed and every reload silently did nothing. It happened
    not to matter in practice only because backend.main/backend.asr are
    imported lazily inside test bodies, by which point AUDIO_DIR was already
    patched. Warning here (instead of staying silent) means a future change
    in import ordering fails loudly instead of quietly leaking test uploads
    into the real data/audio/ directory.
    """
    if mod_name in sys.modules:
        importlib.reload(sys.modules[mod_name])
    else:
        warnings.warn(
            f"temp_audio_dir: '{mod_name}' was not imported yet, so its "
            "cached AUDIO_DIR was not reloaded here. It will still pick up "
            "the patched AUDIO_DIR *if* it's imported for the first time "
            "after this fixture runs -- if that stops being true, uploads "
            "in tests may silently land in the real data/audio/ directory "
            "instead of the temp dir.",
            stacklevel=2,
        )


@pytest.fixture(scope="session", autouse=True)
def temp_audio_dir(tmp_path_factory):
    """
    Session-scoped fixture that redirects AUDIO_DIR to a temp directory.
    Copies existing test fixture files to temp dir for tests that need them.
    All test-uploaded files go to temp dir and are auto-deleted after session.
    """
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
    for mod_name in _AUDIO_DIR_MODULES:
        _reload_if_imported(mod_name)
    
    # After session, restore original env var
    # (temp_dir auto-deleted by pytest)
    yield
    
    os.environ["AUDIO_DIR"] = real_audio_dir
    
    # Reload modules again to restore original behavior
    for mod_name in _AUDIO_DIR_MODULES:
        _reload_if_imported(mod_name)
