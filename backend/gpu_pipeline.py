"""gpu_pipeline - Context managers for GPU pipeline lifecycle management.

Replaces the three-site copy of the acquire/release pattern that previously
lived verbatim in transcribe_with_diarization(), asr_only(), and diarize():

    pipeline_owned = False
    if pipeline is None:
        pipeline = build_*()
        pipeline_owned = True
    try:
        ...
    finally:
        if pipeline_owned and pipeline is not None:
            del pipeline
            gc.collect()
            torch.cuda.empty_cache()

Both context managers accept an ``existing`` keyword argument: if supplied, the
caller owns the lifecycle and we yield as-is with no cleanup.  This preserves
the optional ``pipeline`` parameter in the public API of asr_only() and diarize()
without any behaviour change for callers that pass one in.

Testability improvement: inject ``existing=<mock>`` in tests to skip GPU
allocation entirely and assert that __exit__ was NOT called (i.e. mock
lifecycle was left to the caller), or omit it to verify cleanup occurs even
when an exception propagates out of the with-block.
"""

import gc
from contextlib import contextmanager
from typing import Any, Optional

import torch


@contextmanager
def managed_asr_pipeline(model_id: str, existing: Optional[Any] = None):
    """Yield a ready ASR pipeline; guarantee GPU memory is released on exit.

    Args:
        model_id: HuggingFace model identifier forwarded to build_pipeline().
        existing: Pre-built pipeline whose lifecycle is owned by the caller.
            When supplied we yield it unchanged and skip all cleanup.

    Yields:
        An ASR pipeline ready for inference.

    Raises:
        RuntimeError: If CUDA is unavailable and no existing pipeline was
            provided (propagated from build_pipeline).
    """
    if existing is not None:
        yield existing
        return

    from backend.asr import build_pipeline  # local import avoids circular dep
    pipeline = build_pipeline(model_id)
    try:
        yield pipeline
    finally:
        del pipeline
        gc.collect()
        torch.cuda.empty_cache()


@contextmanager
def managed_diarization_pipeline(existing: Optional[Any] = None):
    """Yield a ready diarization pipeline; guarantee GPU memory is released on exit.

    Args:
        existing: Pre-built pipeline whose lifecycle is owned by the caller.
            When supplied we yield it unchanged and skip all cleanup.

    Yields:
        A pyannote pipeline ready for inference.

    Raises:
        RuntimeError: If CUDA is unavailable and no existing pipeline was
            provided (propagated from build_diarization_pipeline).
    """
    if existing is not None:
        yield existing
        return

    from backend.diarization import build_diarization_pipeline  # local import avoids circular dep
    pipeline = build_diarization_pipeline()
    try:
        yield pipeline
    finally:
        del pipeline
        gc.collect()
        torch.cuda.empty_cache()
