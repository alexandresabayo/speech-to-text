<script setup>
import { ref } from 'vue'
import ConnectivityStatus from './components/ConnectivityStatus.vue'
import DropZone from './components/DropZone.vue'
import ResultState from './components/ResultState.vue'

// Default to localhost for local development
const API_HOST = import.meta.env.VITE_API_HOST || 'http://localhost:8000'
const API_BASE = `${API_HOST}/api`

const transcript = ref(null)
const jobId = ref(null)
const isProcessing = ref(false)
const error = ref(null)
const currentStep = ref(null)
const currentStepLabel = ref(null)
const stepProgress = ref(null)

function formatStepDisplay(step, total, label) {
  return step ? `Step ${step}/${total} — ${label}` : null
}

async function handleFileDropped(file) {
  isProcessing.value = true
  error.value = null
  transcript.value = null
  currentStep.value = null
  currentStepLabel.value = null
  stepProgress.value = null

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
    if (response.headers.get('content-type') === 'text/event-stream') {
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
              } else if (eventData.type === 'done') {
                jobId.value = eventData.job_id
                transcript.value = eventData.transcript
                isProcessing.value = false
                return // Exit the processing loop
              } else if (eventData.type === 'error') {
                jobId.value = eventData.job_id
                throw new Error(eventData.message || 'Processing error')
              }
            } catch (e) {
              console.error('Failed to parse SSE event:', e)
            }
          }
        }
      }
    } else {
      // Fallback to legacy polling mode
      const uploadData = await response.json()
      jobId.value = uploadData.job_id
      
      // Poll for completion (legacy mode)
      await pollJobWithIntermediateResults(uploadData.job_id, (intermediateTranscript) => {
        transcript.value = intermediateTranscript
      })
      
      const resultResponse = await fetch(`${API_BASE}/jobs/${uploadData.job_id}/result`)
      if (!resultResponse.ok) {
        throw new Error('Failed to get transcript')
      }
      
      transcript.value = await resultResponse.json()
    }
  } catch (err) {
    error.value = err.message
  } finally {
    if (isProcessing.value) {
      isProcessing.value = false
    }
  }
}

async function pollJobStatus(jobId) {
  return new Promise((resolve, reject) => {
    const interval = setInterval(async () => {
      try {
        const statusResponse = await fetch(`${API_BASE}/jobs/${jobId}/status`)
        if (!statusResponse.ok) {
          clearInterval(interval)
          reject(new Error('Job not found'))
          return
        }
        
        const statusData = await statusResponse.json()
        
        // Update current stage for progress tracking (004-c)
        if (statusData.current_stage) {
          currentStep.value = statusData.current_stage
        }
        
        if (statusData.status === 'completed') {
          clearInterval(interval)
          currentStep.value = null
          resolve(jobId)
        } else if (statusData.status === 'failed') {
          clearInterval(interval)
          currentStep.value = null
          // Use server error message if available, otherwise generic (004-a)
          const errorMsg = statusData.error || 'Job failed'
          reject(new Error(errorMsg))
        }
        // For 'pending' or 'processing', continue polling
      } catch (err) {
        clearInterval(interval)
        currentStep.value = null
        reject(err)
      }
    }, 1000) // Poll every 1 second
  })
}

async function pollJobWithIntermediateResults(jobId, onUpdate) {
  // Poll job status and call onUpdate with intermediate transcript results
  return new Promise((resolve, reject) => {
    const interval = setInterval(async () => {
      try {
        const statusResponse = await fetch(`${API_BASE}/jobs/${jobId}/status`)
        if (!statusResponse.ok) {
          clearInterval(interval)
          reject(new Error('Job not found'))
          return
        }
        
        const statusData = await statusResponse.json()
        
        if (statusData.status === 'completed') {
          clearInterval(interval)
          currentStep.value = null
          resolve(jobId)
        } else if (statusData.status === 'failed') {
          clearInterval(interval)
          currentStep.value = null
          const errorMsg = statusData.error || 'Job failed'
          reject(new Error(errorMsg))
        } else {
          // Update current stage for progress tracking (004-c)
          if (statusData.current_stage) {
            currentStep.value = statusData.current_stage
          }
          
          // Check for intermediate results (diarization-only transcript)
          if (statusData.status === 'processing') {
            const resultResponse = await fetch(`${API_BASE}/jobs/${jobId}/result`)
            if (resultResponse.ok) {
              const result = await resultResponse.json()
              // Only update if we have segments (intermediate diarization result)
              if (result && result.segments && result.segments.length > 0) {
                onUpdate(result)
              }
            }
          }
        }
      } catch (err) {
        clearInterval(interval)
        currentStep.value = null
        reject(err)
      }
    }, 1000) // Poll every 1 second
  })
}
</script>

<template>
  <div style="max-width: 800px; margin: 0 auto; padding: 20px;">
    <ConnectivityStatus />
    
    <DropZone @file-dropped="handleFileDropped" />
    
    <div v-if="isProcessing" data-testid="processing-state">
      <span style="display: inline-block; margin-right: 8px;">🌀</span>
      {{ stepProgress || 'Processing...' }}
    </div>
    <div v-if="error" style="color: red;" data-testid="error-state">{{ error }}</div>
    
    <ResultState v-if="transcript" :jobId="jobId" :transcript="transcript" />
  </div>
</template>
