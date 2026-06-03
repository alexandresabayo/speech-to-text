<script setup>
import { ref, computed, provide, watch, onMounted, onUnmounted } from 'vue'
import Topbar from './components/Topbar.vue'
import SettingsPanel from './components/SettingsPanel.vue'
import DropZone from './components/DropZone.vue'
import ProcessingState from './components/ProcessingState.vue'
import Sidebar from './components/Sidebar.vue'
import ResultState from './components/ResultState.vue'
import ErrorState from './components/ErrorState.vue'
import SpeakerDisplayMapping from './utils/SpeakerDisplayMapping'
import { ColorAssignment } from './utils/ColorAssignment'

const API_HOST = import.meta.env.VITE_API_HOST || 'http://localhost:8000'
const API_BASE = `${API_HOST}/api`

const appState = ref('empty')
const sidebarCollapsed = ref(true)

const isMobileViewport = ref(false)

function checkViewport() {
  isMobileViewport.value = window.innerWidth < 900
  if (isMobileViewport.value) {
    sidebarCollapsed.value = true
  }
}

onMounted(() => {
  checkViewport()
  window.addEventListener('resize', checkViewport)
})

onUnmounted(() => {
  window.removeEventListener('resize', checkViewport)
})

watch(() => appState.value, (newState) => {
  if (newState === 'result' && metadata.value && transcript.value && !isMobileViewport.value) {
    sidebarCollapsed.value = false
  }
})

watch(() => isMobileViewport.value, (isMobile) => {
  if (isMobile) {
    sidebarCollapsed.value = true
  }
})

const transcript = ref(null)
const jobId = ref(null)
const metadata = ref(null)
const isProcessing = ref(false)
const error = ref(null)
const partialTranscript = ref(null)
const currentStep = ref(null)
const currentStepLabel = ref(null)
const stepProgress = ref(null)
const currentChunk = ref(null)
const totalChunks = ref(null)
const chunkElapsed = ref(null)
const chunkDuration = ref(null)
const paragraphs = ref(null)

const processingSettings = ref({
  model: 'openai/whisper-large-v3-turbo',
  language: 'english',
  numSpeakers: 2
})

const speakerDisplayMapping = ref(null)
const colorAssignment = ref(null)

function initUtilitiesFromTranscript(transcriptSegments) {
  const mapping = new SpeakerDisplayMapping()
  const colors = new ColorAssignment()

  if (transcriptSegments && transcriptSegments.length > 0) {
    mapping.initFromSegments(transcriptSegments)
    colors.buildIndexFromSegments(transcriptSegments)
  }

  speakerDisplayMapping.value = mapping
  colorAssignment.value = colors
}

provide('speakerDisplayMapping', speakerDisplayMapping)
provide('colorAssignment', colorAssignment)

watch([isProcessing, error, transcript, partialTranscript], () => {
  if (error.value) {
    appState.value = 'error'
  } else if (isProcessing.value) {
    appState.value = 'processing'
  } else if (transcript.value || partialTranscript.value) {
    appState.value = 'result'
  } else {
    appState.value = 'empty'
  }
}, { immediate: true })

function formatStepDisplay(step, total, label) {
  return step ? `Step ${step}/${total} — ${label}` : null
}

function handleRetry() {
  error.value = null
  partialTranscript.value = null
  transcript.value = null
  metadata.value = null
  isProcessing.value = false
  appState.value = 'empty'
  sidebarCollapsed.value = true
}

function formatChunkDisplay(current, total, elapsed, duration) {
  if (current === null || total === null) return null
  const displayCurrent = current + 1
  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60)
    const secs = Math.floor(seconds % 60)
    return `${mins}:${secs.toString().padStart(2, '0')}`
  }
  return `chunk ${displayCurrent} / ${total} · ${formatTime(elapsed)} / ${formatTime(duration)}`
}

const combinedProgress = computed(() => {
  const parts = []
  if (stepProgress.value) {
    parts.push(stepProgress.value)
  }
  const chunkDisplay = formatChunkDisplay(currentChunk.value, totalChunks.value, chunkElapsed.value, chunkDuration.value)
  if (chunkDisplay) {
    parts.push(chunkDisplay)
  }
  return parts.join(' — ')
})

function updatePageTitle() {
  const parts = []
  if (currentStep.value) {
    parts.push(`Step ${currentStep.value}/3`)
  }
  if (currentChunk.value !== null && totalChunks.value) {
    const displayCurrent = currentChunk.value + 1
    const formatTime = (seconds) => {
      const mins = Math.floor(seconds / 60)
      const secs = Math.floor(seconds % 60)
      return `${mins}:${secs.toString().padStart(2, '0')}`
    }
    parts.push(`chunk ${displayCurrent}/${totalChunks.value} · ${formatTime(chunkElapsed.value)} / ${formatTime(chunkDuration.value)}`)
  }
  if (parts.length > 0) {
    document.title = `Transcribing: ${parts.join(' · ')}`
  }
}

async function handleFileDropped(file) {
  isProcessing.value = true
  error.value = null
  partialTranscript.value = null
  transcript.value = null
  metadata.value = null
  currentStep.value = null
  currentStepLabel.value = null
  stepProgress.value = null
  currentChunk.value = null
  totalChunks.value = null
  chunkElapsed.value = null
  chunkDuration.value = null
  paragraphs.value = null

  document.title = 'Speech to text'

  try {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('model', processingSettings.value.model)
    formData.append('language', processingSettings.value.language)
    formData.append('num_speakers', processingSettings.value.numSpeakers)

    const response = await fetch(`${API_BASE}/upload`, {
      method: 'POST',
      body: formData,
      headers: {
        'Accept': 'text/event-stream'
      }
    })

    if (!response.ok) {
      let errorMsg = 'Upload failed'
      try {
        const errorData = await response.json()
        errorMsg = errorData.detail || errorMsg
      } catch {
        errorMsg = response.statusText || errorMsg
      }
      throw new Error(errorMsg)
    }

    if (response.headers.get('content-type')?.includes('text/event-stream')) {
      const reader = response.body.getReader()
      const decoder = new TextDecoder()

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const chunk = decoder.decode(value, { stream: true })
        const events = chunk.split('\n\n').filter(e => e.trim())

        for (const event of events) {
          const jsonStart = event.indexOf('data: ')
          if (jsonStart !== -1) {
            const jsonStr = event.slice(jsonStart + 6).trim()
            try {
              const eventData = JSON.parse(jsonStr)

              if (eventData.type === 'step') {
                currentStep.value = eventData.step
                currentStepLabel.value = eventData.label || currentStepLabel.value
                stepProgress.value = formatStepDisplay(
                  eventData.step,
                  eventData.total,
                  eventData.label
                )
                updatePageTitle()
              } else if (eventData.type === 'chunk') {
                currentChunk.value = eventData.current
                totalChunks.value = eventData.total
                chunkElapsed.value = eventData.elapsed
                chunkDuration.value = eventData.duration
                updatePageTitle()
              } else if (eventData.type === 'done') {
                jobId.value = eventData.job_id
                transcript.value = eventData.transcript
                metadata.value = eventData.metadata || null
                if (eventData.paragraphs) {
                  paragraphs.value = eventData.paragraphs
                }
                if (transcript.value && transcript.value.segments) {
                  initUtilitiesFromTranscript(transcript.value.segments)
                }
                isProcessing.value = false
                document.title = 'Speech to text'
                return
              } else if (eventData.type === 'error') {
                jobId.value = eventData.job_id
                error.value = eventData.message || 'Processing error'
                partialTranscript.value = eventData.partial_transcript || null
                isProcessing.value = false
                document.title = 'Speech to text'
                return
              }
            } catch (e) {
              console.error('Failed to parse SSE event:', e)
            }
          }
        }
      }
    }
  } catch (err) {
    error.value = err.message
  } finally {
    if (isProcessing.value) {
      isProcessing.value = false
    }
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
        <!-- Empty state -->
        <div v-if="appState === 'empty'" class="empty-state">
          <DropZone @file-dropped="handleFileDropped" />
          <SettingsPanel v-model="processingSettings" />
        </div>

        <!-- Processing state -->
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

        <!-- Result state -->
        <div v-if="appState === 'result'" class="result-content">
          <ResultState v-if="partialTranscript" :partialTranscript="partialTranscript" data-testid="partial-transcript" />
          <ResultState v-if="transcript && !error" :jobId="jobId" :transcript="transcript" :paragraphs="paragraphs" />
        </div>

        <!-- Error state -->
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

.content-area::-webkit-scrollbar {
  display: none;
}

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