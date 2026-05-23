"""
Transcribe a long English WAV with Whisper + speaker diarization.
Outputs a single .txt file with speaker labels and paragraph-level timestamps.

Usage:
  python transcribe_wav.py audio.wav
  python transcribe_wav.py audio.wav --model turbo          # faster (default)
  python transcribe_wav.py audio.wav --model large          # more accurate
  python transcribe_wav.py audio.wav --num-speakers 3       # default: 2
  python transcribe_wav.py audio.wav --output my_file.txt

Typical workflow:
  python convert_m4a.py audio.m4a          # → audio.wav (16 kHz mono)
  python transcribe_wav.py audio.wav       # → audio.txt

Install:
  pip install transformers torch soundfile numpy huggingface_hub accelerate \
              pyannote.audio tqdm
  export HF_TOKEN=hf_...          # required for pyannote diarization model
"""

from __future__ import annotations

import argparse
import bisect
import itertools
import json
import logging
import math
import os
import sys
import threading
import time
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

import numpy as np
import soundfile as sf
import torch
from tqdm import tqdm

logging.getLogger("transformers").setLevel(logging.ERROR)
logging.getLogger("transformers.modeling_utils").setLevel(logging.ERROR)
logging.getLogger("transformers.generation.utils").setLevel(logging.ERROR)
logging.getLogger("transformers.pipelines").setLevel(logging.ERROR)
logging.getLogger("transformers.tokenization_utils_base").setLevel(logging.ERROR)
logging.getLogger("datasets").setLevel(logging.ERROR)
logging.getLogger("pyannote").setLevel(logging.ERROR)
logging.getLogger("pyannote.audio").setLevel(logging.ERROR)
logging.getLogger("pytorch_lightning").setLevel(logging.ERROR)
logging.getLogger("lightning").setLevel(logging.ERROR)
warnings.filterwarnings("ignore")


# ─────────────────────────────────────────────
# Data model
# ─────────────────────────────────────────────

@dataclass
class Word:
    text:    str
    start:   float | None
    end:     float | None
    speaker: str = "UNKNOWN"


@dataclass
class Paragraph:
    speaker: str
    start:   float | None
    words:   list[str] = field(default_factory=list)

    def render(self, label: str) -> str:
        ts  = _fmt_time(self.start)
        txt = " ".join(self.words)
        return f"[{ts}]  {label}\n{txt}\n"


# ─────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Transcribe audio with Whisper + speaker diarization."
    )
    p.add_argument("audio",              help="Path to the WAV file (16 kHz mono recommended)")
    p.add_argument("--model",            choices=["turbo", "large"], default="turbo",
                   help="turbo = faster, large = more accurate (default: turbo)")
    p.add_argument("--output",           default=None,
                   help="Output .txt path (default: same name as audio)")
    p.add_argument("--language",         default="english",
                   help="Whisper language (default: english)")
    p.add_argument("--num-speakers",     type=int, default=2,
                   help="Expected number of speakers for diarization (default: 2)")
    p.add_argument("--paragraph-every",  type=float, default=300.0,
                   help="Target paragraph break interval in seconds (default: 300)")

    args = p.parse_args()

    if args.num_speakers < 1:
        p.error("--num-speakers must be ≥ 1")

    return args


# ─────────────────────────────────────────────
# Model config
# ─────────────────────────────────────────────

MODEL_CONFIGS: dict[str, dict] = {
    "turbo": {"id": "openai/whisper-large-v3-turbo", "offload": False, "batch": 16},
    "large": {"id": "openai/whisper-large-v3",       "offload": True,  "batch": 4},
}


# ─────────────────────────────────────────────
# Audio loading
# ─────────────────────────────────────────────

def load_audio(path: Path) -> tuple[np.ndarray, int]:
    """Load audio file to a mono float32 array. Raises SystemExit on failure."""
    try:
        array, sr = sf.read(str(path), dtype="float32", always_2d=False)
    except Exception as e:
        sys.exit(
            f"Error reading audio file '{path}': {e}\n"
            "soundfile requires a valid WAV/FLAC/OGG file.\n"
            "To convert from M4A/MP3, run:  ffmpeg -i input.m4a -ar 16000 -ac 1 output.wav"
        )

    if array.ndim == 2:
        array = array.mean(axis=1)

    if len(array) == 0:
        sys.exit(f"Error: audio file '{path}' contains no samples.")

    return array, int(sr)


# ─────────────────────────────────────────────
# Speaker diarization
# ─────────────────────────────────────────────

@dataclass
class DiarizationSegment:
    start:   float
    end:     float
    speaker: str


class SpeakerIndex:
    """
    Thin wrapper around a sorted list of diarization segments that supports
    efficient nearest-speaker lookup via binary search.
    """

    def __init__(self, segments: list[DiarizationSegment]) -> None:
        self._segments = segments                              # sorted by start
        self._starts   = [s.start for s in segments]         # bisect key array

    def speaker_at(self, ts: float) -> str:
        """Return the speaker label closest to timestamp `ts`."""
        if not self._segments:
            return "UNKNOWN"

        # Find insertion point; check both neighbours for the nearest segment.
        idx = bisect.bisect_right(self._starts, ts)
        candidates = self._segments[max(0, idx - 1) : idx + 1]

        best_spk  = candidates[0].speaker
        best_dist = float("inf")
        for seg in candidates:
            if seg.start <= ts <= seg.end:
                return seg.speaker                             # exact hit
            dist = min(abs(ts - seg.start), abs(ts - seg.end))
            if dist < best_dist:
                best_dist = dist
                best_spk  = seg.speaker
        return best_spk


class Spinner:
    """
    Prints an animated spinner with a label on a single line while a
    blocking operation runs in the main thread.  Call .stop(msg) when done.

        with Spinner("Loading model"):
            do_slow_thing()

    Also usable as a plain context manager — prints "done" on exit.
    """

    _FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

    def __init__(self, label: str, interval: float = 0.1) -> None:
        self._label    = label
        self._interval = interval
        self._stop_evt = threading.Event()
        self._thread   = threading.Thread(target=self._spin, daemon=True)

    def _spin(self) -> None:
        for frame in itertools.cycle(self._FRAMES):
            if self._stop_evt.is_set():
                break
            print(f"\r  {frame}  {self._label} …", end="", flush=True)
            time.sleep(self._interval)

    def start(self) -> "Spinner":
        self._thread.start()
        return self

    def stop(self, final: str = "done") -> None:
        self._stop_evt.set()
        self._thread.join()
        print(f"\r  ✓  {self._label} — {final}        ")   # spaces to overwrite

    def __enter__(self) -> "Spinner":
        return self.start()

    def __exit__(self, *_) -> None:
        self.stop()


def _extract_diar_segments(diar_out) -> list[DiarizationSegment]:
    """
    Parse a pyannote pipeline result into a flat list of DiarizationSegments.

    pyannote 3.1+ wraps its result in a DiarizeOutput named-tuple whose
    .annotation field holds the classic Annotation object.  Older builds
    return the Annotation directly.  We unwrap first, then call itertracks().
    """
    # Unwrap DiarizeOutput container (pyannote 3.1+); a bare Annotation has
    # no .annotation attr so getattr falls through to diar_out itself.
    # pyannote 3.1+: DiarizeOutput namedtuple — the Annotation lives at
    # .speaker_diarization.  Older builds returned the Annotation directly.
    annotation = getattr(
        diar_out,
        "speaker_diarization",              # 3.1+
        getattr(diar_out, "annotation",     # hypothetical future rename
        diar_out),                          # bare Annotation (old builds)
    )

    if not hasattr(annotation, "itertracks"):
        public_attrs = [a for a in dir(diar_out) if not a.startswith("_")]
        raise TypeError(
            f"Cannot extract diarization segments from {type(diar_out)!r}.\n"
            f"  diar_out attrs : {public_attrs}\n"
            f"  annotation type: {type(annotation)!r}\n"
            "Please file a bug with the above and your pyannote.audio version."
        )

    return [
        DiarizationSegment(turn.start, turn.end, spk)
        for turn, _, spk in annotation.itertracks(yield_label=True)
    ]


def run_diarization(
    array: np.ndarray,
    sr:    int,
    num_speakers: int,
    hf_token: str,
) -> SpeakerIndex:
    from pyannote.audio import Pipeline as DiarizationPipeline  # local import

    with Spinner("Loading diarization model"):
        pipeline = DiarizationPipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1"
        )
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        pipeline = pipeline.to(device)

    waveform = torch.from_numpy(array).unsqueeze(0)   # (1, T)

    with Spinner("Diarizing audio"):
        diar_out = pipeline(
            {"waveform": waveform, "sample_rate": sr},
            num_speakers=num_speakers,
        )

    # Explicitly free the large tensor; we no longer need it.
    del waveform
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    segments = sorted(_extract_diar_segments(diar_out), key=lambda s: s.start)

    unique = {s.speaker for s in segments}
    print(f"  Found {len(unique)} speaker(s), {len(segments)} segment(s).\n")

    return SpeakerIndex(segments)


# ─────────────────────────────────────────────
# ASR
# ─────────────────────────────────────────────

def build_asr_pipeline(model_key: str) -> object:
    from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor, pipeline
    import logging
    # Suppress the "layers not sharded" accelerate/transformers noise
    logging.getLogger("accelerate").setLevel(logging.ERROR)
    logging.getLogger("transformers").setLevel(logging.ERROR)  # re-arm after import

    cfg   = MODEL_CONFIGS[model_key]
    dtype = torch.float16
    cuda  = torch.cuda.is_available()

    with Spinner(f"Loading Whisper ({cfg['id']})"):
        if cfg["offload"]:
            _model = AutoModelForSpeechSeq2Seq.from_pretrained(
                cfg["id"],
                torch_dtype=dtype,
                low_cpu_mem_usage=True,
                device_map="auto",
                attn_implementation="sdpa",
            )
            _proc = AutoProcessor.from_pretrained(cfg["id"])
            _proc.tokenizer.clean_up_tokenization_spaces = False  # ← fix warning 2
            return pipeline(
                "automatic-speech-recognition",
                model=_model,
                tokenizer=_proc.tokenizer,
                feature_extractor=_proc.feature_extractor,
                torch_dtype=dtype,
            )

        # Non-offload path: load processor explicitly to set the flag
        _proc = AutoProcessor.from_pretrained(cfg["id"])
        _proc.tokenizer.clean_up_tokenization_spaces = False      # ← fix warning 2
        return pipeline(
            "automatic-speech-recognition",
            model=cfg["id"],
            tokenizer=_proc.tokenizer,
            feature_extractor=_proc.feature_extractor,
            dtype=dtype,
            device="cuda" if cuda else "cpu",
            model_kwargs={"attn_implementation": "sdpa"},
        )


def transcribe_chunks(
    asr_pipe,
    array:        np.ndarray,
    sr:           int,
    model_key:    str,
    language:     str,
    speaker_idx:  SpeakerIndex,
) -> Iterator[Word]:
    """Yield Word objects in chronological order, one chunk at a time."""
    cfg          = MODEL_CONFIGS[model_key]
    chunk_s      = 30
    chunk_samp   = chunk_s * sr
    n_chunks     = math.ceil(len(array) / chunk_samp)
    duration_s   = len(array) / sr

    sys.stdout.flush()
    with tqdm(total=n_chunks, unit="chunk", desc="Transcribing", colour="green") as bar:
        for i in range(n_chunks):
            seg_start = i * chunk_samp
            seg_end   = min(seg_start + chunk_samp, len(array))
            offset_s  = seg_start / sr

            result = asr_pipe(
                {"array": array[seg_start:seg_end], "sampling_rate": sr},
                generate_kwargs={"language": language, "task": "transcribe"},
                batch_size=cfg["batch"],
                return_timestamps="word",
            )

            for wc in result.get("chunks", []):
                ts  = wc.get("timestamp", (None, None))
                t_s = (ts[0] + offset_s) if ts[0] is not None else None
                t_e = (ts[1] + offset_s) if ts[1] is not None else None
                txt = wc.get("text", "").strip()
                if not txt:
                    continue
                yield Word(
                    text=txt,
                    start=t_s,
                    end=t_e,
                    speaker=speaker_idx.speaker_at(t_s) if t_s is not None else "UNKNOWN",
                )

            bar.update(1)
            bar.set_postfix_str(
                f"{int(offset_s // 60):02d}:{int(offset_s % 60):02d}"
                f" / {int(duration_s // 60):02d}:{int(duration_s % 60):02d}"
            )


# ─────────────────────────────────────────────
# Paragraph assembly
#
# Rules (in priority order):
#  1. Always break on speaker change (hard boundary).
#  2. Break at the first sentence-ending word once the paragraph target is met.
#  3. Hard-break even mid-sentence at 2× the target (safety valve).
# ─────────────────────────────────────────────

SENTENCE_ENDERS = frozenset(".!?")


def assemble_paragraphs(
    words:          Iterator[Word],
    paragraph_every: float,
) -> list[Paragraph]:
    paragraphs:    list[Paragraph] = []
    cur:           Paragraph | None = None
    last_break_t:  float = 0.0
    pending_break: bool  = False

    for w in words:
        # Initialise first paragraph.
        if cur is None:
            cur = Paragraph(speaker=w.speaker, start=w.start)

        ts              = w.start or 0.0
        elapsed         = ts - last_break_t
        speaker_changed = w.speaker != cur.speaker
        sentence_ended  = bool(w.text) and w.text[-1] in SENTENCE_ENDERS
        hard_break_due  = elapsed >= paragraph_every * 2

        if elapsed >= paragraph_every:
            pending_break = True

        should_flush = (
            (speaker_changed and cur.words)
            or (pending_break and sentence_ended)
            or (hard_break_due and cur.words)
        )

        if should_flush:
            paragraphs.append(cur)
            cur           = Paragraph(speaker=w.speaker, start=w.start)
            last_break_t  = ts
            pending_break = False          # always reset on any flush

        cur.words.append(w.text)

    if cur and cur.words:
        paragraphs.append(cur)

    return paragraphs


# ─────────────────────────────────────────────
# Formatting helpers
# ─────────────────────────────────────────────

def _fmt_time(seconds: float | None) -> str:
    """Format seconds as HH:MM:SS.mmm; returns placeholder if None."""
    if seconds is None:
        return "--:--:--.---"
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}"


def build_speaker_map(paragraphs: list[Paragraph]) -> dict[str, str]:
    """Map raw pyannote labels (SPEAKER_00, …) to stable 'Speaker N' labels
    in order of first appearance."""
    seen: dict[str, str] = {}
    i = 1
    for p in paragraphs:
        if p.speaker not in seen:
            seen[p.speaker] = f"Speaker {i}"
            i += 1
    return seen


# ─────────────────────────────────────────────
# Step cache  (per-audio, per-step JSON files)
# ─────────────────────────────────────────────
#
# Files created next to the audio:
#   audio_step1_diarization.json   – list of {start, end, speaker}
#   audio_step2_words.json         – list of {text, start, end, speaker}
#
# On re-run, any completed step is loaded from disk and skipped entirely.
# Delete a cache file to force that step to re-run.
# ─────────────────────────────────────────────

def _step_path(audio_path: Path, step: int, name: str) -> Path:
    return audio_path.with_name(f"{audio_path.stem}_step{step}_{name}.json")


def save_diarization(path: Path, segments: list[DiarizationSegment]) -> None:
    data = [{"start": s.start, "end": s.end, "speaker": s.speaker} for s in segments]
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_diarization(path: Path) -> SpeakerIndex | None:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        segments = [DiarizationSegment(**d) for d in data]
        return SpeakerIndex(segments)
    except Exception as e:
        print(f"  Warning: cache unreadable ({e}), re-running step.")
        return None


def save_words(path: Path, words: list[Word]) -> None:
    data = [{"text": w.text, "start": w.start, "end": w.end, "speaker": w.speaker}
            for w in words]
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_words(path: Path) -> list[Word] | None:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return [Word(**d) for d in data]
    except Exception as e:
        print(f"  Warning: cache unreadable ({e}), re-running step.")
        return None


# ─────────────────────────────────────────────
# Checkpoint writer
# ─────────────────────────────────────────────

class CheckpointWriter:
    """
    Appends rendered paragraph blocks to a checkpoint file incrementally
    (O(1) per block) and removes the checkpoint once the final file is written.
    """

    def __init__(self, path: Path, header: str) -> None:
        self._path    = path
        self._fh      = path.open("w", encoding="utf-8")
        self._fh.write(header)
        self._fh.flush()
        self._last_t  = 0.0

    def write_block(self, block: str, para_time: float, interval: float) -> None:
        self._fh.write(block)
        if para_time - self._last_t >= interval:
            self._fh.flush()
            self._last_t = para_time

    def close_and_promote(self, final_path: Path, footer: str) -> None:
        self._fh.write(footer)
        self._fh.close()
        self._path.replace(final_path)   # atomic rename where supported


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────

def main() -> None:
    args = parse_args()

    audio_path  = Path(args.audio)
    output_path = Path(args.output) if args.output else audio_path.with_suffix(".txt")
    ckpt_path   = output_path.with_stem(output_path.stem + "_ckpt")
    cfg         = MODEL_CONFIGS[args.model]

    cache_diar  = _step_path(audio_path, 1, "diarization")
    cache_words = _step_path(audio_path, 2, "words")

    if not audio_path.exists():
        sys.exit(f"Error: file not found: {audio_path}")

    # ── HuggingFace auth ──────────────────────────────────────────────────
    hf_token = os.environ.get("HF_TOKEN", "")
    if not hf_token:
        sys.exit(
            "Error: HF_TOKEN environment variable is not set.\n"
            "The pyannote diarization model requires a HuggingFace token.\n"
            "Get one at https://huggingface.co/settings/tokens and run:\n"
            "  export HF_TOKEN=hf_..."
        )

    from huggingface_hub import login
    login(token=hf_token)

    cuda = torch.cuda.is_available()

    print(f"Model        : {cfg['id']}")
    print(f"Diarization  : pyannote/speaker-diarization-3.1  (num_speakers={args.num_speakers})")
    print(f"Audio        : {audio_path}")
    print(f"Output       : {output_path}")
    print(f"Language     : {args.language}")
    print(f"Para. every  : {args.paragraph_every:.0f}s")
    if cuda:
        print(f"GPU          : {torch.cuda.get_device_name(0)}")
        print(f"VRAM         : {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
    else:
        print("GPU          : (none — running on CPU, will be slow)")
    print()

    # ── Load audio ────────────────────────────────────────────────────────
    print("Loading audio file ...")
    array, sr     = load_audio(audio_path)
    duration_s    = len(array) / sr
    duration_min  = duration_s / 60
    print(f"Duration     : {duration_min:.1f} min ({duration_s:.0f}s)")
    print(f"Sample rate  : {sr} Hz\n")

    # ── Step 1: Diarization ───────────────────────────────────────────────
    print("Step 1/3 · Speaker diarization")
    speaker_idx = load_diarization(cache_diar)
    if speaker_idx is not None:
        n_segs = len(speaker_idx._segments)
        n_spk  = len({s.speaker for s in speaker_idx._segments})
        print(f"  ↩  Loaded from cache  ({n_spk} speaker(s), {n_segs} segment(s))  [{cache_diar.name}]\n")
    else:
        speaker_idx = run_diarization(array, sr, args.num_speakers, hf_token)
        save_diarization(cache_diar, speaker_idx._segments)
        print(f"  ✎  Saved → {cache_diar.name}\n")

    # ── Step 2: ASR ───────────────────────────────────────────────────────
    chunk_s  = 30
    n_chunks = math.ceil(len(array) / (chunk_s * sr))
    print(f"Step 2/3 · Transcription  ({n_chunks} × {chunk_s}s chunks)")
    t0 = time.time()
    elapsed_asr = 0.0
    
    words = load_words(cache_words)
    if words is not None:
        print(f"  ↩  Loaded from cache  ({len(words)} words)  [{cache_words.name}]\n")
    else:
        words = []
        cache_words_tmp = cache_words.with_suffix(".tmp.json")
        try:
            for word in transcribe_chunks(
                build_asr_pipeline(args.model),
                array, sr, args.model, args.language, speaker_idx,
            ):
                words.append(word)
        except KeyboardInterrupt:
            # Save whatever was collected before Ctrl-C
            if words:
                save_words(cache_words_tmp, words)
                print(f"\n  ⚠  Interrupted — partial cache saved → {cache_words_tmp.name}")
            raise
        finally:
            pass

        save_words(cache_words, words)             # full cache, atomic
        if cache_words_tmp.exists():
            cache_words_tmp.unlink()               # clean up any partial file
        print(f"\n  ✎  Saved → {cache_words.name}\n")

    # ── Step 3: Assembly ──────────────────────────────────────────────────
    print("Step 3/3 · Paragraph assembly")
    paragraphs = assemble_paragraphs(iter(words), args.paragraph_every)

    rtf = duration_s / elapsed_asr if elapsed_asr > 0 else 0.0
    print(f"  {len(paragraphs)} paragraph(s)  ·  {elapsed_asr / 60:.1f} min  ({rtf:.1f}× real-time)\n")

    if not paragraphs:
        sys.exit("Error: transcription produced no output. Check your audio file.")

    # ── Build output ──────────────────────────────────────────────────────
    try:
        peak_vram = f"{torch.cuda.max_memory_allocated() / 1e9:.2f} GB"
    except Exception:
        peak_vram = "N/A"

    speaker_map = build_speaker_map(paragraphs)

    header = "\n".join([
        f"Transcription: {audio_path.name}",
        f"Model        : {cfg['id']}",
        f"Diarization  : pyannote/speaker-diarization-3.1  (num_speakers={args.num_speakers})",
        f"Duration     : {duration_min:.1f} min",
        f"Generated in : {elapsed_asr / 60:.1f} min  ({rtf:.1f}× real-time)",
        "=" * 70,
        "",
    ]) + "\n"

    footer = "\n" + "\n".join([
        "=" * 70,
        f"Peak VRAM: {peak_vram}",
    ]) + "\n"

    # ── Write with incremental checkpointing ──────────────────────────────
    ckpt = CheckpointWriter(ckpt_path, header)

    for p in paragraphs:
        label = speaker_map.get(p.speaker, p.speaker)
        block = p.render(label)
        ckpt.write_block(block, p.start or 0.0, args.paragraph_every)

    ckpt.close_and_promote(output_path, footer)

    print(f"Transcript saved → {output_path}")
    print(f"Peak VRAM        : {peak_vram}")


if __name__ == "__main__":
    main()
