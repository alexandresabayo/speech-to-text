"""download_models - Fetch Whisper + pyannote model weights.

Run via `make models` (or `python -m backend.download_models`)
before the first `make dev`, so the first transcription doesn't silently
block on multi-GB downloads in the background.
"""

import argparse
import os
import sys

from backend.model_registry import ASR_MODELS_DOWNLOADABLE, DIARIZATION_MODEL_ID


def _download_asr_models(token: str | None) -> None:
    from huggingface_hub import snapshot_download

    for model_id in ASR_MODELS_DOWNLOADABLE:
        print(f"[asr] fetching {model_id} ...")
        snapshot_download(repo_id=model_id, token=token)


def _download_diarization_model(token: str) -> None:
    """Fetch the pyannote pipeline and its (gated) sub-model dependencies.

    pyannote/speaker-diarization-3.1 is a meta-pipeline whose config.yaml
    references other repos (e.g. pyannote/segmentation-3.0) by ID. Only
    Pipeline.from_pretrained() walks that dependency graph and caches
    everything — a plain snapshot_download() of the top-level repo alone
    would silently miss the sub-models.
    """
    try:
        from pyannote.audio import Pipeline
    except ImportError:
        print(
            "pyannote.audio is not installed. Run `make install` first, "
            "or pass --skip-diarization to fetch ASR models only.",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"[diarization] fetching {DIARIZATION_MODEL_ID} ...")
    try:
        Pipeline.from_pretrained(DIARIZATION_MODEL_ID, token=token)
    except Exception as exc:
        print(
            f"[diarization] failed: {exc}\n"
            "If this looks like a 401/403: pyannote/speaker-diarization-3.1\n"
            "and its dependency pyannote/segmentation-3.0 are gated. Accept\n"
            "both models' terms while logged in as the account behind\n"
            "HF_TOKEN, then re-run:\n"
            "  https://huggingface.co/pyannote/speaker-diarization-3.1\n"
            "  https://huggingface.co/pyannote/segmentation-3.0",
            file=sys.stderr,
        )
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-diarization",
        action="store_true",
        help=(
            "Fetch only the ASR (Whisper) models, which are public and need "
            "no token. Useful for deployments that always run with "
            "num_speakers=1, or to avoid the gated pyannote download."
        ),
    )
    args = parser.parse_args()

    token = os.environ.get("HF_TOKEN")

    _download_asr_models(token)

    if args.skip_diarization:
        print("Skipping pyannote diarization model (--skip-diarization).")
    else:
        if not token:
            print(
                "HF_TOKEN is not set. It's required to fetch the gated "
                "pyannote diarization model — see backend/.env.example.\n"
                "Pass --skip-diarization to fetch ASR models only.",
                file=sys.stderr,
            )
            sys.exit(1)
        _download_diarization_model(token)

    print("Done.")


if __name__ == "__main__":
    main()
