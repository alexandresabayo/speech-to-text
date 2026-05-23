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
const isLoading = ref(false)
const error = ref(null)

async function handleFileDropped(file) {
  isLoading.value = true
  error.value = null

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
    
    // Poll for result
    const resultResponse = await fetch(`${API_BASE}/jobs/${jobId}/result`)
    if (!resultResponse.ok) {
      throw new Error('Failed to get transcript')
    }
    
    transcript.value = await resultResponse.json()
  } catch (err) {
    error.value = err.message
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <div style="max-width: 800px; margin: 0 auto; padding: 20px;">
    <ConnectivityStatus />
    
    <DropZone @file-dropped="handleFileDropped" />
    
    <div v-if="isLoading">Processing...</div>
    <div v-if="error" style="color: red;">{{ error }}</div>
    
    <ResultState v-if="transcript" :transcript="transcript" />
  </div>
</template>
