<script setup>
import { ref, onMounted } from 'vue'

const status = ref('Disconnected')

async function checkConnectivity() {
  try {
    const response = await fetch('http://localhost:8000/api/health')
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
