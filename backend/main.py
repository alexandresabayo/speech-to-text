"""FastAPI application for transcription backend."""

import sys
import os
import queue
import json
import asyncio
import threading
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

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

from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from backend.model_registry import ASR_MODELS_DOWNLOADABLE
from backend.models import JobConfiguration, Paragraph, Transcript
from backend.pipeline import PipelineJob, ProgressReporter, TranscriptionPipeline

# ── Constants ─────────────────────────────────────────────────────────────────

ALLOWED_EXTENSIONS = {".wav", ".flac", ".ogg", ".mp3", ".m4a"}

# Derived from the registry so the API never accepts a model the frontend
# can't select. openai/whisper-large-v2 was previously listed here but had
# no corresponding option in SettingsPanel.vue — dropped.
ALLOWED_MODELS = set(ASR_MODELS_DOWNLOADABLE)

AUDIO_DIR = os.environ.get("AUDIO_DIR", "data/audio")


# ── QueueProgressReporter ────────────────────────────────────────────────────

class QueueProgressReporter:
    """ProgressReporter adapter that serialises pipeline events into an SSE queue.

    This is the only place in main.py that knows about the SSE dict format.
    The pipeline itself is entirely decoupled from queue and serialisation.
    """

    def __init__(self, event_queue: queue.Queue, job_id: str) -> None:
        self._q = event_queue
        self._job_id = job_id

    def step_start(self, step: int, total: int, label: str) -> None:
        self._q.put({
            "type": "step", "status": "start",
            "step": step, "total": total, "label": label,
        })

    def step_complete(self, step: int) -> None:
        self._q.put({"type": "step", "status": "complete", "step": step})

    def chunk(self, current: int, total: int, elapsed: float, duration: float) -> None:
        self._q.put({
            "type": "chunk",
            "current": current,
            "total": total,
            "elapsed": round(elapsed, 2),
            "duration": round(duration, 2),
        })

    def done(self, transcript: Transcript, paragraphs: list[Paragraph], metadata: dict) -> None:
        self._q.put({
            "type": "done",
            "job_id": self._job_id,
            "transcript": transcript.model_dump(),
            "paragraphs": Paragraph.render_for_display(paragraphs),
            "metadata": metadata,
        })

    def error(self, message: str, partial: Transcript | None) -> None:
        self._q.put({
            "type": "error",
            "job_id": self._job_id,
            "message": message,
            "partial_transcript": partial.model_dump() if partial else None,
        })


# ── SSE helpers ───────────────────────────────────────────────────────────────

def _format_sse_event(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


async def _event_stream_generator(event_queue: queue.Queue) -> AsyncGenerator[str, None]:
    """Bridge between sync processing thread and async SSE stream."""
    while True:
        try:
            event = await asyncio.to_thread(event_queue.get)
            if event is None:
                break
            yield _format_sse_event(event)
        except Exception:
            break


# ── Thread runner ─────────────────────────────────────────────────────────────

def _run_pipeline_thread(job: PipelineJob, event_queue: queue.Queue) -> None:
    """Target for the background processing thread.

    Runs TranscriptionPipeline.run() and signals end-of-stream with None.
    """
    reporter = QueueProgressReporter(event_queue, job.job_id)
    try:
        pipeline = TranscriptionPipeline()
        pipeline.run(job, reporter)
    finally:
        event_queue.put(None)  # sentinel — end of SSE stream


# ── Validation ────────────────────────────────────────────────────────────────

def _validate_audio_file(filename: str) -> bool:
    """Validate file extension and actual audio content via soundfile."""
    import soundfile as sf

    path = Path(filename)

    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return False

    if not path.exists() or path.stat().st_size == 0:
        return False

    try:
        with sf.SoundFile(str(path), 'r') as f:
            return f.frames > 0
    except Exception:
        return False


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health(full: bool = False):
    """Health check endpoint.

    Quick check (default): verifies GPU availability only.
    Deep check (?full=true): also verifies the ASR pipeline can be built.
    """
    try:
        import torch
        if not torch.cuda.is_available():
            return JSONResponse(
                status_code=500,
                content={"status": "error", "detail": "GPU/CUDA not available"},
            )

        if full:
            from backend.asr import ASR_MODEL_ID
            from backend.gpu_pipeline import managed_asr_pipeline
            with managed_asr_pipeline(ASR_MODEL_ID):
                pass

        return {"status": "ok"}
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"status": "error", "detail": str(e)},
        )


@app.post("/api/upload")
async def upload(
    request: Request,
    file: UploadFile = File(...),
    model: str = Form("openai/whisper-large-v3-turbo"),
    language: str = Form("english"),
    num_speakers: int = Form(2),
):
    """Accept audio file upload and process with SSE streaming.

    Returns Content-Type: text/event-stream.
    Emits step / chunk / done / error events.
    """
    # ── Input validation ──────────────────────────────────────────────────
    if model not in ALLOWED_MODELS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown model: {model}. Allowed: {', '.join(sorted(ALLOWED_MODELS))}",
        )

    if not (1 <= num_speakers <= 10):
        raise HTTPException(
            status_code=400,
            detail=f"num_speakers must be between 1 and 10, got {num_speakers}",
        )

    if Path(file.filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    file_content = await file.read()
    if not file_content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    # Validate audio content via a temp file
    import tempfile
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=Path(file.filename).suffix, delete=False) as tmp:
            tmp.write(file_content)
            temp_path = tmp.name

        if not _validate_audio_file(temp_path):
            raise HTTPException(
                status_code=400,
                detail="Invalid audio file content. File extension does not match actual content.",
            )
    finally:
        if temp_path and Path(temp_path).exists():
            Path(temp_path).unlink()

    # ── Persist and build job ─────────────────────────────────────────────
    from uuid import uuid4
    job_id = str(uuid4())
    audio_path = Path(AUDIO_DIR) / f"{job_id}.wav"
    audio_path.parent.mkdir(parents=True, exist_ok=True)

    with open(audio_path, "wb") as f:
        f.write(file_content)

    config = JobConfiguration(
        asr_model=model,
        language=language,
        num_speakers=num_speakers,
    )
    job = PipelineJob(
        job_id=job_id,
        audio_path=audio_path,
        config=config,
        original_filename=file.filename,
    )

    # ── Stream processing ─────────────────────────────────────────────────
    event_queue: queue.Queue = queue.Queue()

    thread = threading.Thread(
        target=_run_pipeline_thread,
        args=(job, event_queue),
        daemon=True,
    )
    thread.start()

    return StreamingResponse(
        _event_stream_generator(event_queue),
        media_type="text/event-stream",
    )
