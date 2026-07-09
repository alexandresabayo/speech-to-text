<script setup>
import { ref, computed, provide, watch, onMounted, onUnmounted } from 'vue'
import Topbar from './components/Topbar.vue'
import SettingsPanel from './components/SettingsPanel.vue'
import DropZone from './components/DropZone.vue'
import ProcessingState from './components/ProcessingState.vue'
import Sidebar from './components/Sidebar.vue'
import ResultState from './components/ResultState.vue'
import ErrorState from './components/ErrorState.vue'
import { SpeakerRegistry } from './utils/SpeakerRegistry'

const API_HOST = import.meta.env.VITE_API_HOST || 'http://localhost:8000'
const API_BASE = `${API_HOST}/api`

// ── Viewport & sidebar ────────────────────────────────────────────────────────

const appState       = ref('empty')
const sidebarCollapsed = ref(true)
const isMobileViewport = ref(false)

function checkViewport() {
  isMobileViewport.value = window.innerWidth < 900
  if (isMobileViewport.value) sidebarCollapsed.value = true
}

onMounted(() => { checkViewport(); window.addEventListener('resize', checkViewport) })
onUnmounted(() => window.removeEventListener('resize', checkViewport))

watch(() => appState.value, (newState) => {
  if (newState === 'result' && metadata.value && transcript.value && !isMobileViewport.value) {
    sidebarCollapsed.value = false
  }
})

watch(() => isMobileViewport.value, (isMobile) => {
  if (isMobile) sidebarCollapsed.value = true
})

// ── Job state ─────────────────────────────────────────────────────────────────

const transcript        = ref(null)
const jobId             = ref(null)
const metadata          = ref(null)
const isProcessing      = ref(false)
const error             = ref(null)
const partialTranscript = ref(null)
const currentStep       = ref(null)
const currentStepLabel  = ref(null)
const stepProgress      = ref(null)
const currentChunk      = ref(null)
const totalChunks       = ref(null)
const chunkElapsed      = ref(null)
const chunkDuration     = ref(null)
const paragraphs        = ref(null)

const processingSettings = ref({
  model:       'openai/whisper-large-v3-turbo',
  language:    'english',
  numSpeakers: 2
})

// ── SpeakerRegistry — single injectable replaces speakerDisplayMapping + colorAssignment ──

const speakerRegistry = ref(null)

function initRegistryFromTranscript(segments) {
  const registry = new SpeakerRegistry()
  if (segments?.length) registry.initFromSegments(segments)
  speakerRegistry.value = registry
}

provide('speakerRegistry', speakerRegistry)

// ── App state machine ─────────────────────────────────────────────────────────

watch([isProcessing, error, transcript, partialTranscript], () => {
  if (error.value)                              appState.value = 'error'
  else if (isProcessing.value)                  appState.value = 'processing'
  else if (transcript.value || partialTranscript.value) appState.value = 'result'
  else                                          appState.value = 'empty'
}, { immediate: true })

// ── Helpers ───────────────────────────────────────────────────────────────────

function formatStepDisplay(step, total, label) {
  return step ? `Step ${step}/${total} — ${label}` : null
}

function formatChunkDisplay(current, total, elapsed, duration) {
  if (current === null || total === null) return null
  const fmt = (s) => `${Math.floor(s / 60)}:${Math.floor(s % 60).toString().padStart(2, '0')}`
  return `chunk ${current + 1} / ${total} · ${fmt(elapsed)} / ${fmt(duration)}`
}

const combinedProgress = computed(() => {
  const parts = []
  if (stepProgress.value) parts.push(stepProgress.value)
  const cd = formatChunkDisplay(currentChunk.value, totalChunks.value, chunkElapsed.value, chunkDuration.value)
  if (cd) parts.push(cd)
  return parts.join(' — ')
})

function updatePageTitle() {
  const parts = []
  if (currentStep.value) parts.push(`Step ${currentStep.value}/3`)
  if (currentChunk.value !== null && totalChunks.value) {
    const fmt = (s) => `${Math.floor(s / 60)}:${Math.floor(s % 60).toString().padStart(2, '0')}`
    parts.push(`chunk ${currentChunk.value + 1}/${totalChunks.value} · ${fmt(chunkElapsed.value)} / ${fmt(chunkDuration.value)}`)
  }
  if (parts.length) document.title = `Automatic Speech Recognition: ${parts.join(' · ')}`
}

function handleRetry() {
  error.value          = null
  partialTranscript.value = null
  transcript.value     = null
  metadata.value       = null
  isProcessing.value   = false
  appState.value       = 'empty'
  sidebarCollapsed.value = true
}

// ── File upload + SSE stream ──────────────────────────────────────────────────

async function handleFileDropped(file) {
  isProcessing.value   = true
  error.value          = null
  partialTranscript.value = null
  transcript.value     = null
  metadata.value       = null
  currentStep.value    = null
  currentStepLabel.value = null
  stepProgress.value   = null
  currentChunk.value   = null
  totalChunks.value    = null
  chunkElapsed.value   = null
  chunkDuration.value  = null
  paragraphs.value     = null
  document.title       = 'Speech to text'

  try {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('model', processingSettings.value.model)
    formData.append('language', processingSettings.value.language)
    formData.append('num_speakers', processingSettings.value.numSpeakers)

    const response = await fetch(`${API_BASE}/upload`, {
      method: 'POST',
      body: formData,
      headers: { 'Accept': 'text/event-stream' }
    })

    if (!response.ok) {
      let errorMsg = 'Upload failed'
      try { const d = await response.json(); errorMsg = d.detail || errorMsg }
      catch { errorMsg = response.statusText || errorMsg }
      throw new Error(errorMsg)
    }

    if (response.headers.get('content-type')?.includes('text/event-stream')) {
      const reader  = response.body.getReader()
      const decoder = new TextDecoder()

      // Buffer that accumulates raw bytes across read() calls.
      //
      // The `done` event carries the full transcript JSON, which can be
      // several hundred KB for a long recording.  TCP is free to deliver
      // that payload in multiple packets, so a single read() call may
      // contain only part of the SSE event.  Without a buffer the partial
      // data is thrown away on the next iteration and JSON.parse fails on
      // the second half — causing the silent "back to home" failure.
      //
      // Fix: append every decoded chunk to sseBuffer; only extract events
      // once the '\n\n' event terminator is actually present in the buffer.
      // The tail after the last '\n\n' is kept for the next read().
      let sseBuffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        sseBuffer += decoder.decode(value, { stream: true })

        // Extract all complete events (terminated by \n\n) from the buffer.
        let boundary
        while ((boundary = sseBuffer.indexOf('\n\n')) !== -1) {
          const eventStr = sseBuffer.slice(0, boundary)
          sseBuffer      = sseBuffer.slice(boundary + 2)

          const jsonStart = eventStr.indexOf('data: ')
          if (jsonStart === -1) continue
          try {
            const ed = JSON.parse(eventStr.slice(jsonStart + 6).trim())

            if (ed.type === 'step') {
              currentStep.value      = ed.step
              currentStepLabel.value = ed.label || currentStepLabel.value
              stepProgress.value     = formatStepDisplay(ed.step, ed.total, ed.label)
              updatePageTitle()

            } else if (ed.type === 'chunk') {
              currentChunk.value  = ed.current
              totalChunks.value   = ed.total
              chunkElapsed.value  = ed.elapsed
              chunkDuration.value = ed.duration
              updatePageTitle()

            } else if (ed.type === 'done') {
              jobId.value      = ed.job_id
              transcript.value = ed.transcript
              metadata.value   = ed.metadata || null
              if (ed.paragraphs) paragraphs.value = ed.paragraphs
              if (transcript.value?.segments) {
                initRegistryFromTranscript(transcript.value.segments)
              }
              isProcessing.value = false
              document.title     = 'Speech to text'
              return

            } else if (ed.type === 'error') {
              jobId.value             = ed.job_id
              error.value             = ed.message || 'Processing error'
              partialTranscript.value = ed.partial_transcript || null
              isProcessing.value      = false
              document.title          = 'Speech to text'
              return
            }
          } catch (e) {
            console.error('Failed to parse SSE event:', e)
          }
        }
      }
    }
  } catch (err) {
    error.value = err.message
  } finally {
    if (isProcessing.value) isProcessing.value = false
  }
}
</script>

<template>
  <div class="app-root">
    <Sidebar
      v-model="sidebarCollapsed"
      :metadata="metadata"
      :transcript="transcript"
      data-testid="sidebar-component"
      :class="['sidebar-full', { 'collapsed': sidebarCollapsed }]"
    />

    <div class="main-area" :class="{ 'sidebar-collapsed': sidebarCollapsed }">
      <Topbar
        data-testid="topbar"
        :transcript="transcript"
        :partialTranscript="partialTranscript"
        :metadata="metadata"
        :paragraphs="paragraphs"
        @home="handleRetry"
      />

      <div class="content-area">
        <div v-if="appState === 'empty'" class="empty-state">
          <DropZone @file-dropped="handleFileDropped" />
          <SettingsPanel v-model="processingSettings" />
        </div>

        <ProcessingState
          v-if="appState === 'processing'"
          :current-step="currentStep"
          :current-step-label="currentStepLabel"
          :current-chunk="currentChunk"
          :total-chunks="totalChunks"
          :chunk-elapsed="chunkElapsed"
          :chunk-duration="chunkDuration"
          :settings="processingSettings"
          data-testid="processing-state"
        />

        <div v-if="appState === 'result'" class="result-content">
          <ResultState v-if="partialTranscript" :partialTranscript="partialTranscript" data-testid="partial-transcript" />
          <ResultState v-if="transcript && !error" :jobId="jobId" :transcript="transcript" :paragraphs="paragraphs" />
        </div>

        <ErrorState
          v-if="appState === 'error'"
          :error="error"
          :partialTranscript="partialTranscript"
          @retry="handleRetry"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.app-root {
  display: flex;
  height: 100vh;
  width: 100vw;
  position: relative;
  overflow-x: hidden;
  --sidebar-width: 240px;
}

.main-area::after {
  content: '';
  position: fixed;
  top: 44px;
  left: var(--sidebar-width);
  right: 0;
  height: 24px;
  background: linear-gradient(to bottom, var(--bg) 0%, transparent 100%);
  pointer-events: none;
  z-index: 1;
  transition: left var(--t-slide);
}

.sidebar-full {
  position: fixed;
  left: 0;
  top: 0;
  bottom: 0;
  width: var(--sidebar-width);
  z-index: 1;
  transition: width var(--t-slide);
}

.sidebar-full.collapsed {
  --sidebar-width: 40px;
  width: var(--sidebar-width);
}

.main-area {
  flex: 1;
  margin-left: var(--sidebar-width);
  display: flex;
  flex-direction: column;
  height: 100vh;
  transition: margin-left var(--t-slide);
}

.main-area.sidebar-collapsed {
  --sidebar-width: 40px;
  margin-left: var(--sidebar-width);
}

.content-area {
  flex: 1;
  padding: var(--s4);
  overflow-y: auto;
  overflow-x: hidden;
  max-width: 800px;
  margin: 0 auto;
  width: 100%;
  scrollbar-width: none;
}

.content-area::-webkit-scrollbar { display: none; }

.empty-state {
  min-height: 70vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--s4);
}

.result-content {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.error-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--s4);
}
</style>