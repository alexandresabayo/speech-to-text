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
const currentStage = ref(null)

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
          currentStage.value = statusData.current_stage
        }
        
        if (statusData.status === 'completed') {
          clearInterval(interval)
          currentStage.value = null
          resolve(jobId)
        } else if (statusData.status === 'failed') {
          clearInterval(interval)
          currentStage.value = null
          // Use server error message if available, otherwise generic (004-a)
          const errorMsg = statusData.error || 'Job failed'
          reject(new Error(errorMsg))
        }
        // For 'pending' or 'processing', continue polling
      } catch (err) {
        clearInterval(interval)
        currentStage.value = null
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
          currentStage.value = null
          resolve(jobId)
        } else if (statusData.status === 'failed') {
          clearInterval(interval)
          currentStage.value = null
          const errorMsg = statusData.error || 'Job failed'
          reject(new Error(errorMsg))
        } else {
          // Update current stage for progress tracking (004-c)
          if (statusData.current_stage) {
            currentStage.value = statusData.current_stage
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
        currentStage.value = null
        reject(err)
      }
    }, 1000) // Poll every 1 second
  })
}

async function handleFileDropped(file) {
  isProcessing.value = true
  error.value = null
  transcript.value = null
  currentStage.value = null

  try {
    // Upload file
    const formData = new FormData()
    formData.append('file', file)
    
    const uploadResponse = await fetch(`${API_BASE}/upload`, {
      method: 'POST',
      body: formData
    })
    
    if (!uploadResponse.ok) {
      throw new Error('Upload failed')
    }
    
    const uploadData = await uploadResponse.json()
    jobId.value = uploadData.job_id
    
    // Poll for completion, updating with intermediate results
    await pollJobWithIntermediateResults(uploadData.job_id, (intermediateTranscript) => {
      transcript.value = intermediateTranscript
    })
    
    // Once completed, get the final result
    const resultResponse = await fetch(`${API_BASE}/jobs/${uploadData.job_id}/result`)
    if (!resultResponse.ok) {
      throw new Error('Failed to get transcript')
    }
    
    transcript.value = await resultResponse.json()
  } catch (err) {
    error.value = err.message
  } finally {
    isProcessing.value = false
  }
}
</script>

<template>
  <div style="max-width: 800px; margin: 0 auto; padding: 20px;">
    <ConnectivityStatus />
    
    <DropZone @file-dropped="handleFileDropped" />
    
    <div v-if="isProcessing" data-testid="processing-state">
      <span style="display: inline-block; margin-right: 8px;">🌀</span>
      Processing{{ currentStage ? ' - ' + currentStage : '' }}...
    </div>
    <div v-if="error" style="color: red;" data-testid="error-state">{{ error }}</div>
    
    <ResultState v-if="transcript" :jobId="jobId" :transcript="transcript" />
  </div>
</template>
