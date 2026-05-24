"""FastAPI application for transcription API."""

import os
import uuid
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException

app = FastAPI()

# In-memory storage for jobs
# Job structure: {"filename": str, "status": "pending"|"processing"|"completed"|"failed", "result": dict | None}
_jobs = {}

# Allowed audio file extensions
ALLOWED_EXTENSIONS = {".wav", ".flac", ".ogg", ".mp3", ".m4a"}

# Audio directory - resolved at runtime
AUDIO_DIR = os.environ.get("AUDIO_DIR", "data/audio")


def _validate_audio_file(filename: str) -> bool:
    """Validate that the file has an allowed audio extension."""
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def _process_job(job_id: str, audio_path: str) -> None:
    """Process a job by transcribing the audio file.
    
    This function is called to perform the actual ASR transcription.
    It updates the job status from 'pending' to 'processing', then to 'completed'.
    
    Args:
        job_id: The job ID to process
        audio_path: Path to the audio file to transcribe
    """
    from api.asr import transcribe
    
    if job_id not in _jobs:
        return
    
    job = _jobs[job_id]
    
    try:
        # Update status to processing
        job["status"] = "processing"
        
        # Transcribe the audio
        transcript = transcribe(audio_path)
        
        # Update job with result
        job["status"] = "completed"
        job["result"] = transcript
    except Exception as e:
        job["status"] = "failed"
        job["error"] = str(e)


@app.get("/api/health")
def health():
    """Health check endpoint."""
    return {"status": "ok"}


@app.post("/api/upload")
def upload(file: UploadFile = File(...)):
    """Accept audio file upload, create a Job, and return job_id.
    
    The job starts in 'pending' status. In production, a background task
    would call _process_job to transcribe and update the status.
    """
    if not _validate_audio_file(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    
    job_id = str(uuid.uuid4())
    
    # Save the uploaded file to the audio directory
    audio_path = Path(AUDIO_DIR) / f"{job_id}.wav"
    audio_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(audio_path, "wb") as f:
        f.write(file.file.read())
    
    _jobs[job_id] = {"filename": file.filename, "status": "pending", "result": None}
    
    # In production, we would start a background task here:
    # _process_job(job_id, str(audio_path))
    # For now, jobs stay in pending status (tests mock _process_job)
    
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}/status")
def get_job_status(job_id: str):
    """Return current status of a job."""
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"status": _jobs[job_id]["status"]}


@app.get("/api/jobs/{job_id}/result")
def get_job_result(job_id: str):
    """Return Transcript for a completed job, 400 otherwise."""
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    job = _jobs[job_id]
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Job not completed")
    return job["result"]
