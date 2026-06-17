"""MetadataCollector - Assembles the metadata dict for a completed pipeline run.

Previously the module existed but was never called: pipeline.py built the same
dict inline with raw torch.cuda probing scattered through TranscriptionPipeline.run().
The interface mismatch (old signature took a pre-computed processing_stats dict
while pipeline.py computed GPU stats separately) meant the two never connected.

New interface: accept the job identifiers and the two timing values that pipeline.py
already has at the point it builds metadata.  GPU probing moves inside, making
TranscriptionPipeline.run() a one-liner:

    metadata = MetadataCollector().collect(
        original_filename=job.original_filename,
        asr_model=job.config.asr_model,
        duration_s=duration_s,
        processing_time=processing_time,
    )

Testability improvement: GPU probing is now injectable.  Override or subclass
MetadataCollector in tests to return a fixed dict; TranscriptionPipeline tests
run without a GPU and without monkey-patching torch globally.
"""

import torch


class MetadataCollector:
    """Assembles the complete metadata dict for a completed transcription run."""

    def collect(
        self,
        original_filename: str,
        asr_model: str,
        duration_s: float,
        processing_time: float,
    ) -> dict:
        """Probe GPU stats and return the canonical metadata dict.

        Args:
            original_filename: The user-visible filename from the upload
                (e.g. ``"interview.wav"``).
            asr_model: The ASR model identifier used for the run
                (e.g. ``"openai/whisper-large-v3-turbo"``).
            duration_s: Audio duration in seconds (pre-computed cheaply
                via audio_io.audio_duration).
            processing_time: Wall-clock seconds from pipeline start to
                reporter.done() call.

        Returns:
            Dict with keys: filename, model, duration, processing_time, gpu.
            ``gpu`` is always present; its sub-keys are None when CUDA is
            unavailable.
        """
        gpu_device_name, gpu_peak_vram = self._probe_gpu()

        return {
            "filename": original_filename,
            "model": asr_model,
            "duration": round(duration_s, 2),
            "processing_time": round(processing_time, 2),
            "gpu": {
                "device_name": gpu_device_name,
                "peak_vram_gb": gpu_peak_vram,
            },
        }

    # ── Internal helpers ──────────────────────────────────────────────────

    def _probe_gpu(self) -> tuple[str | None, float | None]:
        """Return (device_name, peak_vram_gb) or (None, None) on any failure.

        Failures are silently swallowed: the transcription already succeeded,
        so a missing GPU label must not turn the response into an error.
        """
        if not torch.cuda.is_available():
            return None, None
        try:
            device_name = torch.cuda.get_device_name(0)
            peak_vram = round(torch.cuda.max_memory_allocated() / 1e9, 2)
            return device_name, peak_vram
        except Exception:
            return None, None
