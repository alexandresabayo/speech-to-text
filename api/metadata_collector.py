"""MetadataCollector - Gathers metadata for display and export.

Collects and formats metadata from job configuration and processing stats.
"""

from pathlib import Path


class MetadataCollector:
    """Gathers metadata for display and export."""
    
    def collect(self, audio_path: str | Path, config: dict, processing_stats: dict) -> dict:
        """Collect and format metadata from job inputs.
        
        Args:
            audio_path: Path to the audio file (string or Path object)
            config: Job configuration containing asr_model, language, num_speakers
            processing_stats: Stats containing duration, processing_time, gpu info
            
        Returns:
            Dictionary with filename, model, duration, processing_time, gpu
        """
        # Extract filename
        if isinstance(audio_path, Path):
            filename = audio_path.name
        else:
            filename = Path(audio_path).name
        
        # Extract model from config
        model = config.get("asr_model", "unknown")
        
        # Extract processing stats
        duration = processing_stats.get("duration", 0)
        processing_time = processing_stats.get("processing_time", 0)
        
        # Extract GPU info
        gpu = processing_stats.get("gpu", {})
        gpu_device_name = gpu.get("device_name")
        gpu_peak_vram = gpu.get("peak_vram_gb")
        
        return {
            "filename": filename,
            "model": model,
            "duration": duration,
            "processing_time": processing_time,
            "gpu": {
                "device_name": gpu_device_name,
                "peak_vram_gb": gpu_peak_vram,
            }
        }
