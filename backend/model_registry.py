"""model_registry - Single source of truth for Hugging Face model IDs.

Anything that needs to know which models this app uses, imports from here.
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
