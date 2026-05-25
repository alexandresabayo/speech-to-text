"""FastAPI application for transcription API."""

import sys
import os
import uuid
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException

# Verify Python version matches Docker image (pytorch:2.12.0 uses Python 3.12.3)
if sys.version_info < (3, 12):
    raise RuntimeError(
        f"Python 3.12+ required (Docker uses 3.12.3), got {sys.version}. "
        "Migrate local env: conda env remove -n transcription -y && "
        "conda create -n transcription python=3.12 -y && conda activate transcription"
    )

app = FastAPI()

# Enable CORS for development (UI on port 5173, API on port 8000)
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
def health(full: bool = False):
    """Health check endpoint.
    
    Quick check (default): Verifies GPU availability only.
    Deep check (?full=true): Also verifies the ASR pipeline can be built.
    """
    try:
        # Always verify GPU is available
        import torch
        if not torch.cuda.is_available():
            return {"status": "error", "detail": "GPU/CUDA not available"}, 500
        
        # Deep check: verify pipeline can be built (uses asr.py's module-level cache)
        if full:
            from api.asr import build_pipeline
            build_pipeline()
        
        return {"status": "ok"}
    except Exception as e:
        return {"status": "error", "detail": str(e)}, 500


@app.post("/api/upload")
def upload(file: UploadFile = File(...)):
    """Accept audio file upload, create a Job, and return job_id.
    
    The job starts in 'pending' status and is immediately processed.
    Processing runs synchronously in this implementation.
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
    
    # Process the job synchronously
    # Note: In production with long audio files, this should be a background task
    _process_job(job_id, str(audio_path))
    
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
