"""FastAPI application for transcription API."""

from fastapi import FastAPI

app = FastAPI()


@app.get("/api/health")
def health():
    """Health check endpoint."""
    return {"status": "ok"}
