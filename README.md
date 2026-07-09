## Speech-to-Text

> **Status:** Runs on the machine it was built on and may not run smoothly on yours yet ; actively working on that.  
> On first run for instance, models are downloaded silently in the background, so the app may look stuck when it's actually just fetching them.

<br>
Upload audio and get accurate transcripts with speaker labels. Powered by Whisper for speech recognition and PyAnnote for speaker diarization.

### Features

* Upload WAV, FLAC, OGG, MP3, or M4A files with live progress updates over SSE
* Speaker diarization with configurable speaker count
* Choose between Whisper Large V2, Large V3, or Turbo
* Export transcripts as JSON, SRT, or plain text

### Requirements

* **conda** ([download Miniforge3](https://github.com/conda-forge/miniforge)) to create and manage the Python environment.
* **npm** ([download Node.js](https://nodejs.org/en/download)) to install dependencies and run the frontend.
* **`HF_TOKEN`** in `.env` ([get a token](https://huggingface.co/settings/tokens)) for downloading and using the required Hugging Face models.
* **A configured GPU** is required for Whisper/PyAnnote inference.

### Quickstart

```sh
make install   # Create the Conda environment and install backend/frontend dependencies
make dev       # Start the backend (:8000) and frontend (:5173)
```

Run the test suite:

```sh
make test
```