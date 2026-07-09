/**
 * App.spec.js — behavior-driven tests for the App.vue state machine.
 *
 * The previous version of this file drove the component by reaching into
 * wrapper.vm and setting refs directly (appState, transcript, metadata,
 * paragraphs, error, partialTranscript, isProcessing, isMobileViewport,
 * sidebarCollapsed). Those are implementation details, not App.vue's public
 * contract. Any future refactor that consolidates those refs into a single
 * reactive object, renames one, or changes how the state machine derives
 * appState would break every one of those tests even though the rendered
 * UI was unchanged — and conversely, a real regression in the SSE handling
 * could pass them all, since they never exercised handleFileDropped().
 *
 * This version drives everything through the same surface a real user (or
 * a real network response) would:
 *
 *   - A file arrives via the DropZone's 'file-dropped' emit, not by writing
 *     to wrapper.vm.transcript.
 *   - fetch() is mocked to return a Response-shaped object whose body is a
 *     fake SSE stream (mockSseResponse), so the full parsing loop inside
 *     handleFileDropped actually runs.
 *   - Viewport behavior is driven by changing window.innerWidth and
 *     dispatching a real 'resize' event, not by setting isMobileViewport.
 *
 * Child components are stubbed (as before) to keep this file focused on
 * App.vue's own logic — their own behavior is covered by their own spec
 * files. The stubs differ from the original ones in one respect: they
 * render the props they receive into the DOM (via data-* attributes or
 * text), so assertions can read "what App.vue passed down" from rendered
 * output instead of from a component instance.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import App from './App.vue'

const stubs = {
  Topbar: {
    template: `
      <div data-testid="topbar">
        <span data-testid="app-name">Speech to text</span>
        <div v-if="transcript || partialTranscript" data-testid="export-controls"></div>
      </div>
    `,
    props: ['transcript', 'partialTranscript', 'metadata', 'paragraphs'],
    emits: ['home']
  },
  Sidebar: {
    template: `
      <div
        data-testid="sidebar-component"
        :data-has-metadata="metadata ? 'yes' : 'no'"
        :data-has-transcript="transcript ? 'yes' : 'no'"
      >Sidebar</div>
    `,
    props: ['metadata', 'transcript', 'modelValue'],
    emits: ['update:modelValue']
  },
  ResultState: {
    template: `
      <div
        data-testid="result-state"
        :data-job-id="jobId"
        :data-has-transcript="transcript ? 'yes' : 'no'"
      >{{ paragraphs }}</div>
    `,
    props: ['jobId', 'transcript', 'paragraphs', 'partialTranscript']
  },
  ErrorState: {
    template: `
      <div data-testid="error-state">
        {{ error }}
        <div v-if="partialTranscript" data-testid="partial-transcript">Partial</div>
        <button data-testid="retry-button" @click="$emit('retry')">Retry</button>
      </div>
    `,
    props: ['error', 'partialTranscript'],
    emits: ['retry']
  },
  SettingsPanel: {
    template: `
      <div
        data-testid="settings-panel"
        :data-model="modelValue.model"
        :data-language="modelValue.language"
        :data-speakers="modelValue.numSpeakers"
      >SettingsPanel</div>
    `,
    props: ['modelValue'],
    emits: ['update:modelValue']
  },
  DropZone: {
    template: `<div data-testid="drop-zone">DropZone</div>`,
    emits: ['file-dropped']
  },
  ProcessingState: {
    template: `
      <div
        data-testid="processing-state"
        :data-step-label="currentStepLabel"
        :data-current-chunk="currentChunk"
        :data-total-chunks="totalChunks"
      >ProcessingState</div>
    `,
    props: ['currentStep', 'currentStepLabel', 'currentChunk', 'totalChunks', 'chunkElapsed', 'chunkDuration', 'settings']
  }
}

// ── SSE response mocking ─────────────────────────────────────────────────

function encodeSSE(events) {
  return new TextEncoder().encode(
    events.map((e) => `data: ${JSON.stringify(e)}\n\n`).join('')
  )
}

/**
 * Build a fetch-compatible Response stub whose body streams SSE events.
 *
 * Each entry in `eventBatches` is delivered on its own reader.read() call.
 * That matters: handleFileDropped's `await reader.read()` is a real
 * suspension point, so splitting events across batches lets Vue's
 * reactivity flush between them — the same way real TCP packets would
 * arrive at different times. Once all batches are exhausted, read()
 * returns a promise that never resolves, simulating a stream that hasn't
 * sent its terminal 'done'/'error' event yet. Tests that need the full
 * flow to finish put a 'done' or 'error' event in their last batch, which
 * makes handleFileDropped return before it ever reaches that hanging read.
 */
function mockSseResponse(eventBatches) {
  let i = 0
  return {
    ok: true,
    headers: { get: (key) => (key.toLowerCase() === 'content-type' ? 'text/event-stream' : null) },
    body: {
      getReader() {
        return {
          read: () => {
            if (i < eventBatches.length) {
              const value = encodeSSE(eventBatches[i])
              i += 1
              return Promise.resolve({ done: false, value })
            }
            return new Promise(() => {}) // stream still open, nothing more sent yet
          }
        }
      }
    }
  }
}

function mockFailedUploadResponse(detail) {
  return {
    ok: false,
    statusText: 'Bad Request',
    json: async () => ({ detail })
  }
}

const audioFile = new File(['fake audio bytes'], 'meeting.wav', { type: 'audio/wav' })

function dropFile(wrapper, file = audioFile) {
  wrapper.findComponent('[data-testid="drop-zone"]').vm.$emit('file-dropped', file)
}

// ── Viewport helpers ──────────────────────────────────────────────────────
//
// jsdom defines window.innerWidth as a getter-only property, and these spec
// files run as ES modules (strict mode), so a plain `window.innerWidth = x`
// throws. Redefining the property is the standard workaround.

function setViewportWidth(width) {
  Object.defineProperty(window, 'innerWidth', { writable: true, configurable: true, value: width })
}

describe('App', () => {
  let originalInnerWidth

  beforeEach(() => {
    global.fetch = vi.fn()
    originalInnerWidth = window.innerWidth
  })

  afterEach(() => {
    setViewportWidth(originalInnerWidth)
    vi.restoreAllMocks()
  })

  const createWrapper = () => mount(App, { global: { stubs } })

  // ── Empty state ──────────────────────────────────────────────────────

  it('renders Topbar at the top', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="topbar"]').exists()).toBe(true)
  })

  it('shows only DropZone and SettingsPanel in the empty state', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="drop-zone"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="settings-panel"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="processing-state"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="result-state"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="error-state"]').exists()).toBe(false)
  })

  it('renders SettingsPanel above DropZone in the empty state', () => {
    const wrapper = createWrapper()
    const emptyState = wrapper.find('.empty-state')
    const html = emptyState.html()
    const settingsPos = html.indexOf('data-testid="settings-panel"')
    const dropZonePos = html.indexOf('data-testid="drop-zone"')
    expect(settingsPos).toBeGreaterThan(-1)
    expect(dropZonePos).toBeGreaterThan(-1)
    expect(dropZonePos).toBeLessThan(settingsPos)
  })

  it('passes the documented default settings down to SettingsPanel', () => {
    const wrapper = createWrapper()
    const panel = wrapper.find('[data-testid="settings-panel"]')
    expect(panel.attributes('data-model')).toBe('openai/whisper-large-v3-turbo')
    expect(panel.attributes('data-language')).toBe('english')
    expect(panel.attributes('data-speakers')).toBe('2')
  })

  // ── Upload → processing → result / error flow ──────────────────────────

  it('uploads the dropped file with the current settings as form data', async () => {
    global.fetch.mockResolvedValue(mockSseResponse([[{ type: 'step', status: 'start', step: 1, total: 1, label: 'x' }]]))
    const wrapper = createWrapper()

    dropFile(wrapper)
    await flushPromises()

    expect(global.fetch).toHaveBeenCalledTimes(1)
    const [url, init] = global.fetch.mock.calls[0]
    expect(url).toContain('/api/upload')
    expect(init.method).toBe('POST')
    const uploadedFile = init.body.get('file')
    expect(uploadedFile).toBeInstanceOf(File)
    expect(uploadedFile.name).toBe('meeting.wav')
    expect(init.body.get('model')).toBe('openai/whisper-large-v3-turbo')
    expect(init.body.get('language')).toBe('english')
    expect(init.body.get('num_speakers')).toBe('2')
  })

  it('sends settings the user changed via SettingsPanel, not just the defaults', async () => {
    global.fetch.mockResolvedValue(mockSseResponse([[{ type: 'step', status: 'start', step: 1, total: 1, label: 'x' }]]))
    const wrapper = createWrapper()

    await wrapper.findComponent('[data-testid="settings-panel"]').vm.$emit('update:modelValue', {
      model: 'openai/whisper-large-v3',
      language: 'french',
      numSpeakers: 4
    })

    dropFile(wrapper)
    await flushPromises()

    const [, init] = global.fetch.mock.calls[0]
    expect(init.body.get('model')).toBe('openai/whisper-large-v3')
    expect(init.body.get('language')).toBe('french')
    expect(init.body.get('num_speakers')).toBe('4')
  })

  it('shows ProcessingState with the latest step label while the stream is mid-flight', async () => {
    global.fetch.mockResolvedValue(mockSseResponse([
      [{ type: 'step', status: 'start', step: 1, total: 3, label: 'Speaker detection' }]
    ]))
    const wrapper = createWrapper()

    dropFile(wrapper)
    await flushPromises()
    await wrapper.vm.$nextTick()

    expect(wrapper.find('[data-testid="drop-zone"]').exists()).toBe(false)
    const processing = wrapper.find('[data-testid="processing-state"]')
    expect(processing.exists()).toBe(true)
    expect(processing.attributes('data-step-label')).toBe('Speaker detection')
  })

  it('forwards chunk progress events to ProcessingState', async () => {
    global.fetch.mockResolvedValue(mockSseResponse([
      [{ type: 'step', status: 'start', step: 2, total: 3, label: 'Automatic Speech Recognition' }],
      [{ type: 'chunk', current: 2, total: 10, elapsed: 12.3, duration: 60 }]
    ]))
    const wrapper = createWrapper()

    dropFile(wrapper)
    await flushPromises()
    await wrapper.vm.$nextTick()

    const processing = wrapper.find('[data-testid="processing-state"]')
    expect(processing.attributes('data-current-chunk')).toBe('2')
    expect(processing.attributes('data-total-chunks')).toBe('10')
  })

  it('renders the completed transcript and shows export controls once the stream finishes', async () => {
    global.fetch.mockResolvedValue(mockSseResponse([
      [{ type: 'step', status: 'start', step: 2, total: 2, label: 'Automatic Speech Recognition' }],
      [{
        type: 'done',
        job_id: 'job-123',
        transcript: { segments: [{ start: 0, end: 1, text: 'hi', speaker: 'SPEAKER_00' }] },
        paragraphs: '[0.00] SPEAKER_00: hi',
        metadata: { filename: 'meeting.wav', model: 'openai/whisper-large-v3-turbo' }
      }]
    ]))
    const wrapper = createWrapper()

    dropFile(wrapper)
    await flushPromises()
    await wrapper.vm.$nextTick()

    expect(wrapper.find('[data-testid="processing-state"]').exists()).toBe(false)
    const result = wrapper.find('[data-testid="result-state"]')
    expect(result.exists()).toBe(true)
    expect(result.attributes('data-job-id')).toBe('job-123')
    expect(result.attributes('data-has-transcript')).toBe('yes')
    expect(wrapper.find('[data-testid="export-controls"]').exists()).toBe(true)
  })

  it('shows ErrorState with the partial transcript when the pipeline reports an error', async () => {
    global.fetch.mockResolvedValue(mockSseResponse([
      [{
        type: 'error',
        job_id: 'job-456',
        message: 'Diarization failed: boom',
        partial_transcript: { segments: [{ start: 0, end: 1, text: 'partial text', speaker: 'SPEAKER_00' }] }
      }]
    ]))
    const wrapper = createWrapper()

    dropFile(wrapper)
    await flushPromises()
    await wrapper.vm.$nextTick()

    const errorState = wrapper.find('[data-testid="error-state"]')
    expect(errorState.exists()).toBe(true)
    expect(errorState.text()).toContain('Diarization failed: boom')
    expect(wrapper.find('[data-testid="partial-transcript"]').exists()).toBe(true)
  })

  it('surfaces the server-provided error detail when the upload request itself fails', async () => {
    global.fetch.mockResolvedValue(mockFailedUploadResponse('Invalid audio file content.'))
    const wrapper = createWrapper()

    dropFile(wrapper)
    await flushPromises()
    await wrapper.vm.$nextTick()

    const errorState = wrapper.find('[data-testid="error-state"]')
    expect(errorState.exists()).toBe(true)
    expect(errorState.text()).toContain('Invalid audio file content.')
  })

  it('returns to the empty state when retrying after an error', async () => {
    global.fetch.mockResolvedValue(mockSseResponse([
      [{ type: 'error', job_id: 'job-456', message: 'boom', partial_transcript: null }]
    ]))
    const wrapper = createWrapper()

    dropFile(wrapper)
    await flushPromises()
    await wrapper.vm.$nextTick()
    expect(wrapper.find('[data-testid="error-state"]').exists()).toBe(true)

    await wrapper.find('[data-testid="retry-button"]').trigger('click')

    expect(wrapper.find('[data-testid="error-state"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="drop-zone"]').exists()).toBe(true)
  })

  // ── Responsive sidebar ──────────────────────────────────────────────────

  it('starts with the sidebar collapsed', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="sidebar-component"]').classes()).toContain('collapsed')
  })

  it('auto-expands the sidebar once a result is ready on a desktop-width viewport, then re-collapses if the viewport narrows', async () => {
    setViewportWidth(1200)
    global.fetch.mockResolvedValue(mockSseResponse([[{
      type: 'done',
      job_id: 'job-789',
      transcript: { segments: [{ start: 0, end: 1, text: 'hi', speaker: 'SPEAKER_00' }] },
      paragraphs: '[0.00] SPEAKER_00: hi',
      metadata: { filename: 'meeting.wav' }
    }]]))
    const wrapper = createWrapper()

    dropFile(wrapper)
    await flushPromises()
    await wrapper.vm.$nextTick()

    const sidebar = wrapper.find('[data-testid="sidebar-component"]')
    expect(sidebar.classes()).not.toContain('collapsed')

    setViewportWidth(600)
    window.dispatchEvent(new Event('resize'))
    await wrapper.vm.$nextTick()

    expect(sidebar.classes()).toContain('collapsed')
  })

  it('keeps the sidebar collapsed when a result becomes ready on a mobile-width viewport', async () => {
    setViewportWidth(600)
    global.fetch.mockResolvedValue(mockSseResponse([[{
      type: 'done',
      job_id: 'job-321',
      transcript: { segments: [{ start: 0, end: 1, text: 'hi', speaker: 'SPEAKER_00' }] },
      paragraphs: '[0.00] SPEAKER_00: hi',
      metadata: { filename: 'meeting.wav' }
    }]]))
    const wrapper = createWrapper()

    dropFile(wrapper)
    await flushPromises()
    await wrapper.vm.$nextTick()

    expect(wrapper.find('[data-testid="sidebar-component"]').classes()).toContain('collapsed')
  })
})
