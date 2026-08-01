"""MetadataCollector - Assembles the metadata dict for a completed pipeline run.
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
