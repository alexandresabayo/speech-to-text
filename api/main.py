"""FastAPI application for transcription API."""

import sys
import os
import uuid
import queue
import json
import asyncio
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request, Response
from fastapi.responses import StreamingResponse

import warnings
warnings.filterwarnings("ignore")

# Verify Python version (3.12+ required)
if sys.version_info < (3, 12):
    raise RuntimeError(
        f"Python 3.12+ required, got {sys.version}. "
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

# Import JobConfiguration for default config
from api.models import JobConfiguration



# Allowed audio file extensions
ALLOWED_EXTENSIONS = {".wav", ".flac", ".ogg", ".mp3", ".m4a"}

# Allowed ASR models (allowlist for validation)
ALLOWED_MODELS = {
    "openai/whisper-large-v3-turbo",
    "openai/whisper-large-v3",
    "openai/whisper-large-v2",
}

# Audio directory - resolved at runtime
AUDIO_DIR = os.environ.get("AUDIO_DIR", "data/audio")


def _format_sse_event(data: dict) -> str:
    """Format a dictionary as an SSE event.
    
    SSE format: "data: <json>\n\n"
    
    Args:
        data: Dictionary to send as event payload
        
    Returns:
        Formatted SSE event string
    """
    return f"data: {json.dumps(data)}\n\n"


def _get_step_labels(num_speakers: int) -> list[str]:
    """Get step labels based on speaker count.
    
    Args:
        num_speakers: Number of speakers (1 or more)
        
    Returns:
        List of 3 step labels
    """
    if num_speakers > 1:
        return ["Speaker detection", "Transcribing", "Assembling transcript"]
    else:
        return ["Analyzing audio", "Transcribing", "Assembling transcript"]


async def _event_stream_generator(event_queue: queue.Queue) -> AsyncGenerator[str, None]:
    """Async generator that yields events from a queue.
    
    Bridges between sync processing (which puts events in queue) and
    async SSE streaming (which yields events to client).
    
    Args:
        event_queue: Queue containing event dictionaries
        
    Yields:
        Formatted SSE event strings
    """
    while True:
        try:
            # Get next event from queue (non-blocking for async)
            # Use asyncio.to_thread to avoid blocking the event loop
            event = await asyncio.to_thread(event_queue.get)
            if event is None:
                # Sentinel value to signal end of stream
                break
            yield _format_sse_event(event)
        except queue.Empty:
            # No more events, end stream
            break
        except Exception:
            # Any other error, end stream
            break


def _process_job_with_sse(
    job_id: str,
    audio_path: str,
    event_queue: queue.Queue,
    num_speakers: int = 2,
    original_filename: str = None,
    model: str = "openai/whisper-large-v3-turbo",
    language: str = "english"
) -> None:
    """Process a job and emit SSE events to the provided queue.
    
    Args:
        job_id: The job ID (for reference, not used for state)
        audio_path: Path to the audio file to transcribe
        event_queue: Queue to send SSE events to
        num_speakers: Number of expected speakers
        original_filename: Original uploaded filename for metadata
        model: ASR model to use
        language: Language for transcription
    """
    from api.asr import asr_only, assemble_paragraphs
    from api.diarization import diarize
    from api.models import Paragraph
    import soundfile as sf
    import gc
    import torch
    import time
    
    step_labels = _get_step_labels(num_speakers)
    total_steps = 3
    
    # Track processing time from first step start
    processing_start_time = None
    
    try:
        # Load audio once upfront
        array, sr = sf.read(str(audio_path), dtype="float32", always_2d=False)
        if array.ndim == 2:
            array = array.mean(axis=1)
        audio_duration = len(array) / sr
        
        # Emit step 1 start - mark processing start time
        processing_start_time = time.time()
        event_queue.put({
            "type": "step",
            "status": "start",
            "step": 1,
            "total": total_steps,
            "label": step_labels[0]
        })
        
        # Step 1: Diarization (if multiple speakers)
        diarization_segments = []
        if num_speakers > 1:
            try:
                diarization_result = diarize(audio_path, num_speakers=num_speakers)
                diarization_segments = [
                    (seg.start, seg.end, seg.speaker)
                    for seg in diarization_result.segments
                ]
            except Exception as e:
                # Diarization failed - emit error event
                event_queue.put({
                    "type": "error",
                    "job_id": job_id,
                    "message": f"Diarization failed: {e}",
                    "partial_transcript": None
                })
                event_queue.put(None)  # Signal end
                return
        
        # Emit step 1 complete
        event_queue.put({
            "type": "step",
            "status": "complete",
            "step": 1,
            "total": total_steps
        })
        
        # Define chunk callback for ASR
        def chunk_callback(current: int, total: int, elapsed: float, duration: float):
            """Emit chunk event to SSE stream."""
            event_queue.put({
                "type": "chunk",
                "current": current,
                "total": total,
                "elapsed": round(elapsed, 2),
                "duration": round(duration, 2)
            })
        
        # Emit step 2 start
        event_queue.put({
            "type": "step",
            "status": "start",
            "step": 2,
            "total": total_steps,
            "label": step_labels[1]
        })
        
        # Step 2: ASR
        from api.models import JobConfiguration
        config = JobConfiguration(
            asr_model=model,
            language=language,
            num_speakers=num_speakers
        )
        
        try:
            transcript = asr_only(
                audio_path,
                config=config,
                diarization_segments=diarization_segments if num_speakers > 1 else None,
                chunk_callback=chunk_callback
            )
        except Exception as e:
            # ASR failed at chunk level - emit error with partial transcript if available
            from api.asr import ChunkProcessingError
            partial_transcript = None
            if isinstance(e, ChunkProcessingError):
                partial_transcript = e.partial_transcript.model_dump() if e.partial_transcript else None
            
            event_queue.put({
                "type": "error",
                "job_id": job_id,
                "message": str(e),
                "partial_transcript": partial_transcript
            })
            event_queue.put(None)  # Signal end
            return
        
        # Emit step 2 complete
        event_queue.put({
            "type": "step",
            "status": "complete",
            "step": 2,
            "total": total_steps
        })
        
        # Emit step 3 start
        event_queue.put({
            "type": "step",
            "status": "start",
            "step": 3,
            "total": total_steps,
            "label": step_labels[2]
        })
        
        # Step 3: Assemble paragraphs
        paragraphs = assemble_paragraphs(transcript.segments)
        
        # Emit step 3 complete
        event_queue.put({
            "type": "step",
            "status": "complete",
            "step": 3,
            "total": total_steps
        })
        
        # Calculate processing time
        processing_time = time.time() - processing_start_time if processing_start_time else 0.0
        
        # Collect GPU info
        gpu_device_name = None
        gpu_peak_vram_gb = None
        if torch.cuda.is_available():
            try:
                gpu_device_name = torch.cuda.get_device_name(0)
                gpu_peak_vram_gb = round(torch.cuda.max_memory_allocated() / 1e9, 2)
            except Exception:
                pass
        
        # Build metadata object
        metadata = {
            "filename": original_filename or Path(audio_path).name,
            "model": config.asr_model,
            "duration": round(audio_duration, 2),
            "processing_time": round(processing_time, 2),
            "gpu": {
                "device_name": gpu_device_name,
                "peak_vram_gb": gpu_peak_vram_gb
            }
        }
        
        # Emit done event
        event_queue.put({
            "type": "done",
            "job_id": job_id,
            "transcript": transcript.model_dump(),
            "paragraphs": Paragraph.render_for_display(paragraphs),
            "metadata": metadata
        })
        
    except Exception as e:
        # Emit error event
        event_queue.put({
            "type": "error",
            "job_id": job_id,
            "message": str(e),
            "partial_transcript": None
        })
    finally:
        # Clean up
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        # Signal end of stream
        event_queue.put(None)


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
async def upload(
    request: Request,
    file: UploadFile = File(...),
    model: str = Form("openai/whisper-large-v3-turbo"),
    language: str = Form("english"),
    num_speakers: int = Form(2)
):
    """Accept audio file upload and process with SSE streaming.
    
    Returns an SSE stream with step progress events and final results.
    
    - Accepts model, language, num_speakers as Form parameters with defaults
    - Returns Content-Type: text/event-stream
    - Emits step start/complete events for 3 processing steps
    - Emits chunk events during transcription for progress tracking
    - Emits done event with transcript and paragraphs on completion
    - Emits error event with partial transcript on failure
    """
    # Validate model against allowlist
    if model not in ALLOWED_MODELS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown model: {model}. Allowed models: {', '.join(sorted(ALLOWED_MODELS))}"
        )
    
    # Validate num_speakers range (1-10)
    if num_speakers < 1 or num_speakers > 10:
        raise HTTPException(
            status_code=400,
            detail=f"num_speakers must be between 1 and 10, got {num_speakers}"
        )
    
    # Validate file extension first (fast check)
    if Path(file.filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    
    # Read the uploaded file content into memory
    file_content = await file.read()
    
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
    
    # Generate job ID and save the uploaded file to the audio directory
    # Use the string job_id for filename (JobId is str-compatible)
    from uuid import uuid4
    job_id = str(uuid4())
    audio_path = Path(AUDIO_DIR) / f"{job_id}.wav"
    audio_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(audio_path, "wb") as f:
        f.write(file_content)
    
    # Create event queue for SSE streaming
    event_queue: queue.Queue = queue.Queue()
    
    # Start processing in a background thread that will put events in the queue
    import threading
    thread = threading.Thread(
        target=_process_job_with_sse,
        args=(job_id, str(audio_path), event_queue, num_speakers, file.filename, model, language),
        daemon=True
    )
    thread.start()
    
    # Return SSE streaming response
    return StreamingResponse(
        _event_stream_generator(event_queue),
        media_type="text/event-stream"
    )



