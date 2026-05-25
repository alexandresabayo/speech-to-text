<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const status = ref('Disconnected')

// Use service name in Docker, localhost in dev
// Default to localhost for local development
const API_HOST = import.meta.env.VITE_API_HOST || 'http://localhost:8000'

let connectivityInterval = null

async function checkConnectivity() {
  try {
    const response = await fetch(`${API_HOST}/api/health`)
    if (response.ok) {
      const data = await response.json()
      if (data.status === 'ok') {
        status.value = 'Connected'
        if (connectivityInterval) {
          clearInterval(connectivityInterval)
          connectivityInterval = null
        }
        return
      }
    }
  } catch {
    // fetch failed
  }
  status.value = 'Disconnected'
}

onMounted(() => {
  checkConnectivity()
  connectivityInterval = setInterval(checkConnectivity, 3000)
})

onUnmounted(() => {
  if (connectivityInterval) {
    clearInterval(connectivityInterval)
  }
})
</script>

<template>
  <div>{{ status }}</div>
</template>
