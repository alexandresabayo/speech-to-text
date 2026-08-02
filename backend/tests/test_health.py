"""Tests for API health endpoint."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch


@pytest.mark.integration
def test_health_endpoint_returns_ok():
    """GET /api/health returns 200 OK with status: ok.
    
    Requires GPU to be available. Run with: pytest -m integration
    """
    from backend.main import app
    
    client = TestClient(app)
    response = client.get("/api/health")
    
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_endpoint_returns_500_when_gpu_unavailable():
    """GET /api/health returns HTTP 500 (not 200) with status: error when CUDA
    is unavailable.

    Regression test: the handler used to `return {...}, 500` from a plain
    FastAPI path function, which FastAPI serializes as a 200 OK response
    whose body is the two-element list `[{...}, 500]` — the status code was
    never actually set. Does not require a GPU to run.
    """
    from backend.main import app

    client = TestClient(app)
    with patch("torch.cuda.is_available", return_value=False):
        response = client.get("/api/health")

    assert response.status_code == 500
    body = response.json()
    assert body["status"] == "error"
    assert "GPU/CUDA not available" in body["detail"]


def test_health_endpoint_returns_500_on_unexpected_error():
    """GET /api/health returns HTTP 500 with status: error when pipeline
    construction raises during a deep (?full=true) check.

    Does not require a GPU to run.
    """
    from backend.main import app

    client = TestClient(app)
    with patch("torch.cuda.is_available", return_value=True), \
         patch("backend.asr.build_pipeline", side_effect=RuntimeError("boom")):
        response = client.get("/api/health", params={"full": "true"})

    assert response.status_code == 500
    body = response.json()
    assert body["status"] == "error"
    assert "boom" in body["detail"]


def test_deep_health_check_releases_gpu_pipeline():
    """GET /api/health?full=true releases the GPU pipeline after building it.

    Regression test: the deep health check used to call build_pipeline()
    directly, bypassing managed_asr_pipeline, so the loaded model was never
    explicitly released (no del/gc.collect()/torch.cuda.empty_cache()) --
    unlike every other pipeline call site in the codebase (ADR-0010).
    Repeated ?full=true probes would progressively leak GPU memory.

    Does not require a real GPU: build_pipeline is mocked, only the
    cleanup calls made by managed_asr_pipeline are asserted -- same pattern
    as test_diarization.py's test_diarize_cleans_up_pipeline_when_created.
    """
    from backend.main import app

    client = TestClient(app)
    with patch("torch.cuda.is_available", return_value=True), \
         patch("backend.asr.build_pipeline", return_value=object()) as mock_build, \
         patch("backend.gpu_pipeline.gc.collect") as mock_gc, \
         patch("backend.gpu_pipeline.torch.cuda.empty_cache") as mock_empty_cache:
        response = client.get("/api/health", params={"full": "true"})

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    mock_build.assert_called_once()
    mock_gc.assert_called_once()
    mock_empty_cache.assert_called_once()
