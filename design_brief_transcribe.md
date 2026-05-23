# Design Brief — Speech-to-Text App UI
**Local Application · Docker · Vue 3 + Vanilla CSS**

---

## Philosophy

Sober, distraction-free, content-first. The UI gets out of the way of the transcript. This is a **tool**, not a publication — the aesthetic is tight, utilitarian, with a dense information hierarchy. Think "quiet workstation".

The central metaphor is not the AI chat column but the **editor**: a focused document surface with a thin control rail. The transcript is the document. Everything else recedes.

Interactivity is purposeful and immediate — no decorative motion, no onboarding fluff. The one indulgence: a carefully orchestrated arrival of the transcript once processing completes.

---

## Application States

Four distinct states. Each is a full-screen composition. No tabs, no modal stacks.

### 1 · Drop State (idle)

The entry point and the resting state after a job completes.

- Centered drop zone, large enough to feel intentional, small enough to leave breathing room around it
- Drop zone border: dashed, `--cloud-dark`, low contrast against `--bg-medium` — it should feel like an invitation, not a demand
- On drag-over: border transitions to `--brand-secondary`, fill lifts to `--bg-light`
- Below the drop zone: a collapsible configuration panel (collapsed by default)
  - **Model** — `turbo` (default) / `large`
  - **Language** — text input, defaults to `english`
  - **Number of speakers** — stepper, 1–8, defaults to `2`
  - **Paragraph interval** — slider, 60s–600s, defaults to `300s`
- The config panel expands on a single small trigger ("Options ↓") — never visible by default. The defaults are sane; power users find the toggle.
- Accepted formats listed in `--cloud-medium` below the drop zone: WAV · FLAC · OGG · MP3 · M4A

### 2 · Processing State

- The drop zone collapses. The space is taken by a **step progress indicator**.
- Three steps, rendered vertically in the center column:
  - `Step 1/3 — Speaker diarization`
  - `Step 2/3 — Transcription`
  - `Step 3/3 — Paragraph assembly`
- Active step: `--text-primary`, animated activity indicator (subtle pulse or spinner using `--brand-secondary`)
- Completed steps: `--cloud-medium`, with a `✓` prefix
- Pending steps: `--cloud-dark`
- Below the active step: a sub-progress line for ASR chunk progress (`chunk 12 / 48 · 00:05:30 / 00:23:47`)
- No cancel button in v1. Closing the tab = losing the job. Acceptable for a local tool.
- The page title (`<title>`) updates with step progress so the user can monitor from another tab.

### 3 · Result State (transcript view)

The primary working state. This is where the user spends most time.

#### Layout

Two-panel split:

- **Left panel — Transcript** (~65–70% width) : the document surface, independently scrollable
- **Right panel — Controls** (~30–35% width) : metadata, speaker legend, export actions

The split is fixed in v1 (no resize handle — kept for simplicity). On first load, the transcript panel animates in from opacity 0 with a 240ms ease-out. No translation. Just a clean fade-in — the content materializing.

A thin fixed header bar (≈44px) sits above both panels:
- Left: filename + duration
- Right: export button(s)


#### Transcript Panel

The layout remains a continuous top-to-bottom document, optimizing for long-form reading and editing. To instantly distinguish speakers without wasting horizontal space like a chat bubble UI, it uses a "theater script" approach:

Each paragraph is a discrete block with alternating visual anchors:

- **Alternating Indentation:** Paragraph alignment shifts slightly based on the speaker. For example, Speaker 1 is fully flush left. Speaker 2 is indented by `3rem`. This instantly breaks the "wall of text" and makes the conversational ping-pong obvious.
- **Speaker Indicator:** A solid vertical border (`3px` wide, using the speaker's assigned color) runs down the left edge of the paragraph block.

```text  Speaker 1                ← Clickable to rename
┃ Lorem ipsum dolor sit amet,
┃ consectetur adipiscing elit.

       Speaker 2          ← Indented block
      ┃ Sed do eiusmod tempor incididunt 
      ┃ ut labore et dolore magna aliqua.

```

* **Timestamp:** `IBM Plex Mono`, `--cloud-medium`, ~0.8rem. Clicking seeks to that position (audio playback, future feature — reserve the affordance now).
* **Speaker label:** `IBM Plex Sans`, semi-bold, color-matched to the speaker's vertical indicator. Click → inline rename input (see Speaker Renaming below).
* **Paragraph body:** `IBM Plex Mono`, `--text-primary`, ~0.95rem, generous `line-height: 1.7`. The choice of Mono for transcript body is intentional — it reads as raw, unpolished output, honest about its machine origin.
* **Paragraph separator:** Generous `margin-bottom`, no visible rule. The whitespace and alternating indentation act as natural separators.
* **Editable surface:** Each paragraph body is a `contenteditable` div — directly editable, no separate "edit mode" toggle.
* **Focus state:** Background lifts to `--bg-light`, and the left vertical border changes to `--brand-primary` to indicate active editing.
* No toolbar. No formatting. Plain text only.

#### Speaker Renaming

- Click on any speaker label → label becomes an inline text input, pre-filled with current name
- Pressing Enter or clicking away confirms the rename
- The new name is applied **globally** — all paragraphs with that `speaker_raw` value update immediately (Vue reactivity, no round-trip)
- The rename is serialized into the export
- The `speakerMap` persists for the duration of the session; a page reload resets to default labels (acceptable for v1)

#### Controls Panel

Minimal. From top to bottom:

1. **Metadata block** — filename, model used, duration, processing time, GPU/CPU
2. **Speaker legend** — one row per speaker: colored dot (brand greens, cycling if >3 speakers), current display name (editable, same inline behavior as in transcript), raw ID in `--cloud-medium`
3. **Divider**
4. **Export section**:
   - Primary button: "Download as .txt" — generates the same format as the existing script output (header + paragraphs with labels + footer)
   - Secondary: "Copy to clipboard" — copies the rendered text
   - Tertiary (text link): "Export JSON" — exports the word-level JSON (power user escape hatch)

### 4 · Error State

- Centered, minimal.
- Short error message in `--system-error`
- Sub-detail (stderr fragment, if available) in `--cloud-medium`, monospace
- Single action: "Try again" → returns to Drop State, preserving config panel settings

---

## Navigation

No sidebar. This is a single-purpose tool, not a content site. The nav surface is:
- The fixed header bar in Result State
- The "← New file" text link in the header (returns to Drop State, confirms if there are unsaved edits)

No SPA router needed in v1. Vue's `v-if` / conditional rendering on a state enum (`'idle' | 'processing' | 'result' | 'error'`) is sufficient.

---

## Mobile

Not a priority. The tool is desktop-only in practice (GPU/CPU processing, local Docker stack). Responsive CSS is applied to prevent breakage on narrow viewports, but no mobile-specific UX design. A minimum viable experience at 768px wide is the target floor.

---

## Typography

| Role | Font | Weight | Size | Color |
|---|---|---|---|---|
| UI labels, config | IBM Plex Sans | 400 | 0.875rem | `--text-medium` |
| Speaker label | IBM Plex Sans | 600 | 0.8rem | `--brand-secondary` |
| Timestamp | IBM Plex Mono | 400 | 0.8rem | `--cloud-medium` |
| Transcript body | IBM Plex Mono | 400 | 0.95rem | `--text-primary` |
| Button primary | IBM Plex Sans | 500 | 0.875rem | `--text-primary` |
| Metadata values | IBM Plex Mono | 400 | 0.8rem | `--cloud-light` |
| Error text | IBM Plex Mono | 400 | 0.9rem | `--system-error` |

Line-height: `1.7` for transcript body, `1.4` for all UI chrome.

---

## Color Application

Token usage for this project specifically:

| Token | Used for |
|---|---|
| `--bg-medium` | Application ground — all panels |
| `--bg-dark` | Fixed header bar, panel separators |
| `--bg-light` | Focused paragraph, config panel background, drop zone hover |
| `--cloud-dark` | Drop zone border (idle), pending steps |
| `--cloud-medium` | Timestamps, metadata labels, raw speaker IDs, completed steps |
| `--cloud-light` | Metadata values, accepted format list |
| `--text-primary` | Transcript body, primary text |
| `--text-medium` | UI labels, config options |
| `--text-dark` | Dimmed notes, captions |
| `--brand-primary` | Focus border on editing paragraph, primary button fill |
| `--brand-secondary` | Speaker labels, active step indicator, drop zone drag-over, speaker dots |
| `--brand-tertiary` | Completed step background hint, subtle pills |
| `--system-focus` | Keyboard focus rings everywhere |
| `--system-error` | Error state text, inline validation |

---

## Motion & Interaction

Restrained. This is a utility, not a demo.

| Interaction | Motion |
|---|---|
| Drag-over drop zone | Border + fill transition, `150ms ease` |
| Drop zone → processing | Height collapse, `240ms cubic-bezier(0.16, 1, 0.3, 1)` |
| Step completion `✓` | Opacity 0→1, `120ms ease` |
| Transcript arrival | Panel fade-in, `240ms ease-out`, no translate |
| Paragraph focus | Background + border, `100ms ease` — fast, feels like direct manipulation |
| Speaker rename confirm | Name updates instantly, no animation |
| Button hover | `--brand-primary` → slightly lighter fill, `100ms ease` |

No looping animations except the ASR chunk progress sub-line (a discrete counter update, not animated). The spinner for processing steps is a simple CSS rotation on a minimal arc — not a branded loading screen.

---

## Resolved Decisions

- **Edit mode**: always-on `contenteditable`, revealed by focus. No toggle button.
- **Undo**: browser native (`Ctrl+Z`) within each paragraph block. No custom undo history in v1.
- **Autosave**: not implemented. The download button is the save action.
- **Audio playback**: timestamp click is a reserved affordance, not implemented in v1. The `<time>` element is already there; the handler is a no-op stub.
- **Multi-file**: not supported in v1. Drop a new file → confirm dialog → returns to idle.
- **Dark mode only**: the palette is dark-native. No light mode. No toggle.
- **Font size**: fixed. No user preference in v1.
