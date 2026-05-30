<script setup>
import { ref, computed, provide } from 'vue'
import ConnectivityStatus from './components/ConnectivityStatus.vue'
import DropZone from './components/DropZone.vue'
import InfoPanel from './components/InfoPanel.vue'
import ResultState from './components/ResultState.vue'
import SpeakerDisplayMapping from './utils/SpeakerDisplayMapping'
import { ColorAssignment } from './utils/ColorAssignment'

// Default to localhost for local development
const API_HOST = import.meta.env.VITE_API_HOST || 'http://localhost:8000'
const API_BASE = `${API_HOST}/api`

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

// Create speaker display mapping and color assignment utilities
const speakerDisplayMapping = ref(null)
const colorAssignment = ref(null)

// Initialize utilities when transcript is available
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

// Provide utilities to child components
provide('speakerDisplayMapping', speakerDisplayMapping)
provide('colorAssignment', colorAssignment)

function formatStepDisplay(step, total, label) {
  return step ? `Step ${step}/${total} — ${label}` : null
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

  // Reset page title
  document.title = 'Transcription App'

  try {
    // Upload file with SSE streaming
    const formData = new FormData()
    formData.append('file', file)
    
    const response = await fetch(`${API_BASE}/upload`, {
      method: 'POST',
      body: formData,
      headers: {
        'Accept': 'text/event-stream'
      }
    })
    
    if (!response.ok) {
      // For non-2xx responses, try to get error message
      let errorMsg = 'Upload failed'
      try {
        const errorData = await response.json()
        errorMsg = errorData.detail || errorMsg
      } catch {
        // If we can't parse JSON, use the status text
        errorMsg = response.statusText || errorMsg
      }
      throw new Error(errorMsg)
    }
    
    // Check if we got SSE stream
    if (response.headers.get('content-type')?.includes('text/event-stream')) {
      // Use SSE streaming
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        
        const chunk = decoder.decode(value, { stream: true })
        // Process each complete event (separated by \n\n)
        const events = chunk.split('\n\n').filter(e => e.trim())
        
        for (const event of events) {
          // Parse "data: <json>" format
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
                // In SSE mode, paragraphs are included in the done event
                if (eventData.paragraphs) {
                  // Store paragraphs separately for ResultState
                  paragraphs.value = eventData.paragraphs
                }
                // Initialize speaker display mapping and color assignment
                if (transcript.value && transcript.value.segments) {
                  initUtilitiesFromTranscript(transcript.value.segments)
                }
                isProcessing.value = false
                document.title = 'Transcription App'
                return // Exit the processing loop
              } else if (eventData.type === 'error') {
                jobId.value = eventData.job_id
                error.value = eventData.message || 'Processing error'
                partialTranscript.value = eventData.partial_transcript || null
                isProcessing.value = false
                document.title = 'Transcription App'
                return // Exit the processing loop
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
  <div style="max-width: 800px; margin: 0 auto; padding: 20px;">
    <ConnectivityStatus />
    
    <DropZone @file-dropped="handleFileDropped" />
    
    <div v-if="isProcessing" data-testid="processing-state">
      <span style="display: inline-block; margin-right: 8px;">🌀</span>
      {{ combinedProgress || 'Processing...' }}
    </div>
    <div v-if="error" style="color: red;" data-testid="error-state">{{ error }}</div>
    
    <!-- InfoPanel - shown when transcript exists -->
    <InfoPanel 
      v-if="transcript && !error && metadata" 
      :metadata="metadata" 
      :transcript="transcript" 
      :paragraphs="paragraphs"
      data-testid="info-panel"
    />
    
    <ResultState v-if="partialTranscript" :partialTranscript="partialTranscript" data-testid="partial-transcript" />
    <ResultState v-if="transcript && !error" :jobId="jobId" :transcript="transcript" :paragraphs="paragraphs" />
  </div>
</template>
