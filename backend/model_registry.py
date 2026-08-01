"""model_registry - Single source of truth for Hugging Face model IDs.

Previously ASR_MODEL_ID lived in asr.py, DIARIZATION_MODEL_ID lived in
diarization.py, and the allow-list of selectable ASR models was duplicated a
third time in main.py's ALLOWED_MODELS (which had drifted: it listed
openai/whisper-large-v2 even though the frontend's SettingsPanel dropdown
never offered it, so it was accepted by the API but unreachable from the UI).

Anything that needs to know which models this app uses — the inference
code, the API's validation, and the `make models` download script — now
imports from here instead of hardcoding or re-deriving the list.
"""

ASR_MODEL_DEFAULT = "openai/whisper-large-v3-turbo"

# Kept in sync with frontend/src/components/SettingsPanel.vue's modelOptions,
# which currently offers exactly these two. openai/whisper-large-v2 was
# dropped: it was accepted by the backend but had no way to be selected in
# the UI. Add a model here *and* to SettingsPanel.vue together, not just here.
ASR_MODELS_DOWNLOADABLE = [
    "openai/whisper-large-v3-turbo",
    "openai/whisper-large-v3",
]

DIARIZATION_MODEL_ID = "pyannote/speaker-diarization-3.1"
