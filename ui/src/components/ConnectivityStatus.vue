<script setup>
import { ref, onMounted } from 'vue'

const status = ref('Disconnected')

// Use service name in Docker, localhost in dev
// Default to localhost for local development
const API_HOST = import.meta.env.VITE_API_HOST || 'http://localhost:8000'

async function checkConnectivity() {
  try {
    const response = await fetch(`${API_HOST}/api/health`)
    if (response.ok) {
      const data = await response.json()
      if (data.status === 'ok') {
        status.value = 'Connected'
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
})
</script>

<template>
  <div>{{ status }}</div>
</template>
