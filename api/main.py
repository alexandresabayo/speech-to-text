"""FastAPI application for transcription API."""

import uuid
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException

app = FastAPI()

# In-memory storage for uploaded files and jobs
_jobs = {}

# Allowed audio file extensions
ALLOWED_EXTENSIONS = {".wav", ".flac", ".ogg", ".mp3", ".m4a"}

# Mock transcript with hardcoded segments
_MOCK_TRANSCRIPT = {
    "segments": [
        {"start": 0.0, "end": 2.5, "text": "Hello, how are you today?", "speaker": "SPEAKER_00"},
        {"start": 2.5, "end": 4.0, "text": "I'm doing well, thank you.", "speaker": "SPEAKER_01"},
        {"start": 4.0, "end": 6.5, "text": "That's great to hear!", "speaker": "SPEAKER_00"},
    ]
}


def _validate_audio_file(filename: str) -> bool:
    """Validate that the file has an allowed audio extension."""
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


@app.get("/api/health")
def health():
    """Health check endpoint."""
    return {"status": "ok"}


@app.post("/api/upload")
def upload(file: UploadFile = File(...)):
    """Accept audio file upload and return job_id."""
    if not _validate_audio_file(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    job_id = str(uuid.uuid4())
    _jobs[job_id] = {"filename": file.filename}
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}/result")
def get_job_result(job_id: str):
    """Return mock Transcript for a job."""
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return _MOCK_TRANSCRIPT
