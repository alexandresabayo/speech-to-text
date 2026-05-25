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
    """Validate that the file has an allowed audio extension AND valid audio content.
    
    Uses soundfile to attempt to read the file. Returns False if:
    - File extension is not in ALLOWED_EXTENSIONS
    - File does not exist
    - File is empty
    - File content is not valid audio (soundfile cannot read it)
    
    Args:
        filename: Path to the audio file to validate
        
    Returns:
        True if file is valid audio, False otherwise
    """
    import soundfile as sf
    
    path = Path(filename)
    
    # Check extension first (fast rejection)
    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return False
    
    # Check file exists and is not empty
    if not path.exists() or path.stat().st_size == 0:
        return False
    
    # Try to read the file to validate content
    try:
        with sf.SoundFile(str(path), 'r') as f:
            # If we can open it and read at least one frame, it's valid
            # We don't need to read all frames, just verify it's readable
            if f.frames > 0:
                return True
            return False
    except Exception:
        # soundfile.read() failed - not a valid audio file
        return False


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
    
    The job starts in 'pending' status. Processing runs in a background thread
    to avoid blocking the upload response, which would cause timeouts for long audio files.
    """
    # Validate file extension first (fast check)
    if Path(file.filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    
    # Read the uploaded file content into memory
    file_content = file.file.read()
    
    # If empty, reject
    if not file_content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )
    
    # Validate the actual audio content by creating a temp file
    # This ensures the content is valid audio, not just the extension
    temp_path = None
    try:
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=Path(file.filename).suffix, delete=False) as tmp:
            tmp.write(file_content)
            temp_path = tmp.name
        
        if not _validate_audio_file(temp_path):
            raise HTTPException(
                status_code=400,
                detail="Invalid audio file content. File extension does not match actual content."
            )
    finally:
        # Clean up temp file
        if temp_path and Path(temp_path).exists():
            Path(temp_path).unlink()
    
    job_id = str(uuid.uuid4())
    
    # Save the uploaded file to the audio directory
    audio_path = Path(AUDIO_DIR) / f"{job_id}.wav"
    audio_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(audio_path, "wb") as f:
        f.write(file_content)
    
    _jobs[job_id] = {"filename": file.filename, "status": "pending", "result": None}
    
    # Start processing in a background thread to avoid blocking the response
    # This prevents uvicorn from dropping the connection due to long processing times
    import threading
    thread = threading.Thread(
        target=_process_job,
        args=(job_id, str(audio_path)),
        daemon=True  # Daemon thread won't prevent process exit
    )
    thread.start()
    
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
