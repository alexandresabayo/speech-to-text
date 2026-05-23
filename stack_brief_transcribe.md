# Project Brief — Speech-to-Text & Diarization App

## Context

Local desktop-class application for AI-assisted audio transcription with speaker diarization. Single user, no cloud hosting, no deployment surface. The interface wraps an existing Python pipeline (Whisper + pyannote) in a usable GUI that replaces the current CLI workflow.

**Prototyping Reference:** The original, fully functional `transcribe_wav.py` script will remain at the root of the project repository. Until the new application is completely validated, this script serves as the absolute source of truth for the technical choices, pipeline logic, and successful ML integrations established during the prototyping phase.

Builder is comfortable with complex tooling. Full fidelity to the ML stack and its constraints (VRAM, model loading times, HF token) must be preserved — not abstracted away.

---

## Hosting Architecture

**100% local. No cloud surface whatsoever.**

```bash
git clone <repo>
docker compose up
# → http://localhost:5173

```

A single `docker compose up` starts everything. Two services:

* `api` — FastAPI (Python) : ML pipeline, file I/O, progress streaming
* `ui` — Vite dev server (Node) : Vue 3 frontend, proxies `/api` to the Python service

In production local (if a leaner experience is needed), the Vite build output can be served as static files directly by FastAPI, collapsing to a single service. For day-to-day use, the two-service dev mode is the canonical experience.

---

## Chosen Stack

### Backend — `api` service

**FastAPI** — Python-native, async, minimal boilerplate. Natural fit: the ML code is already Python, FastAPI just provides the HTTP boundary.

**Server-Sent Events (SSE)** — for real-time progress streaming during transcription. The pipeline is inherently step-sequential (diarization → ASR chunks → assembly); SSE maps cleanly to this without the overhead of WebSockets. The frontend listens to a single `/api/transcribe/stream` endpoint that emits structured progress events.

**Uvicorn** — ASGI server, included in the FastAPI ecosystem.

**ffmpeg** (in the Docker image) — handles format conversion at ingestion: M4A, MP3, OPUS, OGG → 16 kHz mono WAV. The existing script assumed pre-converted files; the API layer absorbs this step transparently.

**python-multipart** — for audio file upload.

**Existing ML stack** — extracted from `transcribe_wav.py`:

* `transformers` — Whisper (`openai/whisper-large-v3-turbo` / `openai/whisper-large-v3`)
* `pyannote.audio 3.1+` — speaker diarization (`pyannote/speaker-diarization-3.1`)
* `torch` (CUDA if available, CPU fallback)
* `soundfile`, `numpy`, `tqdm`
* `huggingface_hub` — model download + HF_TOKEN auth

**Step cache** — preserved from the original script (JSON files per audio, per step). The API exposes cache status per job so the UI can indicate which steps are fresh vs. re-running.

### Frontend — `ui` service

**Vue 3** (Composition API, `<script setup>`) — fully community-governed, MIT, no corporate capture. All interactive state (job status, transcript paragraphs, speaker names, edit history) lives in Vue's reactivity system.

**Vite** — build tool and dev server. Handles HMR, proxies `/api` requests to the FastAPI service. Zero config for a Vue 3 project.

**Vanilla CSS** — no Tailwind. Full pixel control, tokens via CSS custom properties. Open Props imported optionally for spacing/scale utilities.

**No component library** — all UI is handwritten. The scope (file drop, progress view, transcript editor) doesn't justify a dependency.

**EventSource API** — native browser API for consuming SSE. No library needed.

**Self-hosted fonts** — `.woff2` committed to the repo:

* **IBM Plex Sans** — body / UI chrome (OFL)
* **IBM Plex Mono** — transcript display, timestamps, speaker labels (OFL)

No Google Fonts CDN. No external pings.

### Data Model (API ↔ UI contract)

The existing Python data model (`Word`, `Paragraph`) from `transcribe_wav.py` becomes the JSON contract:

```typescript
// SSE event types emitted during processing
type ProgressEvent =
  | { type: "step"; step: 1 | 2 | 3; label: string; detail?: string }
  | { type: "chunk"; index: number; total: number; offset_s: number; duration_s: number }
  | { type: "done"; job_id: string }
  | { type: "error"; message: string }

// Final transcript payload (GET /api/jobs/:id/result)
interface Paragraph {
  speaker_raw: string        // "SPEAKER_00"
  speaker_label: string      // "Speaker 1" (remappable by user)
  start: number              // seconds
  words: string[]
  text: string               // pre-joined
}

interface TranscriptResult {
  job_id: string
  audio_filename: string
  model: "turbo" | "large"
  language: string
  num_speakers: number
  duration_s: number
  paragraphs: Paragraph[]
  generated_at: string       // ISO timestamp
}

```

Speaker renaming (e.g. "Speaker 1" → "Alice") is a **client-side operation** — the API returns `speaker_label` as a default; the UI maintains a `speakerMap` override that is applied at render time and serialized into the download.

---

## Docker Compose Architecture

```yaml
services:

  api:
    build: ./api
    ports: ["8000:8000"]
    volumes:
      - ./data/audio:/audio       # uploaded files + step caches
      - ./data/models:/root/.cache/huggingface  # model weights persist across runs
    environment:
      - HF_TOKEN=${HF_TOKEN}      # from .env at project root
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]  # optional; graceful CPU fallback if absent

  ui:
    build: ./ui
    ports: ["5173:5173"]
    depends_on: [api]

```

**Model weight persistence** is a first-class concern. Mounting `/root/.cache/huggingface` to a named volume means models are downloaded once and reused across container rebuilds — critical given Whisper large-v3 is ~3 GB.

**`.env` pattern** for `HF_TOKEN`:

```
HF_TOKEN=hf_...

```

The `.env` file is gitignored. The README documents the setup step explicitly.

---

## Job Lifecycle

```
POST /api/jobs          { filename, model, language, num_speakers }
→ { job_id }            (file already uploaded via POST /api/upload)

GET  /api/jobs/:id/stream   (SSE — step/chunk/done events)
GET  /api/jobs/:id/result   (JSON transcript, after done)
GET  /api/jobs/:id/export   (plain text, same format as current .txt output)

```

Jobs are ephemeral — stored in memory (or a simple SQLite via aiosqlite if persistence is desired). No external database. Job files live in the `/audio` volume.

---

## CI/CD

None. This is a local tool. Versioning via git tags. No build pipeline.

---

## Open Source Posture

No GAFAM dependencies. No analytics. No telemetry.

| Dependency | License | Notes |
| --- | --- | --- |
| FastAPI | MIT | No corporate capture |
| Vue 3 | MIT | Community-governed |
| Vite | MIT | — |
| transformers | Apache 2.0 | HuggingFace, not GAFAM |
| pyannote.audio | MIT | Academic origin |
| torch | BSD | Meta-originated but widely acceptable |
| IBM Plex fonts | OFL | IBM open-source, self-hosted |

No Google services. No analytics. No telemetry. The only external network call is the initial HuggingFace model download, which is cached locally.

---

## Key Design Decisions

| Decision | Choice | Reason |
| --- | --- | --- |
| Reference Logic | `transcribe_wav.py` | Kept at root as functional source of truth until UI validation |
| Backend framework | FastAPI | Python-native, minimal, async, SSE-friendly |
| Progress protocol | SSE | Sequential pipeline maps cleanly; simpler than WS |
| Frontend framework | Vue 3 | Community-governed, MIT, no corporate capture |
| Build tool | Vite | Fastest DX for Vue 3, minimal config |
| Styling | Vanilla CSS | Full control, no Tailwind lock-in |
| Fonts | IBM Plex Sans + Mono (self-hosted) | Monospace transcript display, GDPR-clean |
| Speaker renaming | Client-side only | No round-trip needed, serialized into export |
| Model cache | Docker volume mount | Survives container rebuilds, ~3 GB one-time cost |
| Audio conversion | ffmpeg in Docker image | Absorbs format diversity at the boundary |
| Job persistence | In-memory (+ volume files) | Local tool, no DB overhead |
| HF auth | `.env` / env var | Existing pattern from the script, gitignored |
