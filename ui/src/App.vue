<script setup>
import { ref } from 'vue'
import ConnectivityStatus from './components/ConnectivityStatus.vue'
import DropZone from './components/DropZone.vue'
import ResultState from './components/ResultState.vue'

// Use service name in Docker, localhost in dev
// Default to localhost for local development
const API_HOST = import.meta.env.VITE_API_HOST || 'http://localhost:8000'
const API_BASE = `${API_HOST}/api`

const transcript = ref(null)
const isProcessing = ref(false)
const error = ref(null)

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
        
        if (statusData.status === 'completed') {
          clearInterval(interval)
          resolve(jobId)
        } else if (statusData.status === 'failed') {
          clearInterval(interval)
          reject(new Error('Job failed'))
        }
        // For 'pending' or 'processing', continue polling
      } catch (err) {
        clearInterval(interval)
        reject(err)
      }
    }, 1000) // Poll every 1 second
  })
}

async function handleFileDropped(file) {
  isProcessing.value = true
  error.value = null
  transcript.value = null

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
    const jobId = uploadData.job_id
    
    // Poll for completion using /status endpoint
    await pollJobStatus(jobId)
    
    // Once completed, get the result
    const resultResponse = await fetch(`${API_BASE}/jobs/${jobId}/result`)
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
      Processing...
    </div>
    <div v-if="error" style="color: red;" data-testid="error-state">{{ error }}</div>
    
    <ResultState v-if="transcript" :transcript="transcript" />
  </div>
</template>
