<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const isConnected = ref(false)

// Default to localhost for local development
const API_HOST = import.meta.env.VITE_API_HOST || 'http://localhost:8000'

let connectivityInterval = null

async function checkConnectivity() {
  try {
    const response = await fetch(`${API_HOST}/api/health`)
    if (response.ok) {
      const data = await response.json()
      if (data.status === 'ok') {
        isConnected.value = true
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
  isConnected.value = false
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
  <div data-testid="topbar" class="topbar">
    <span class="app-name">Transcription App</span>
    <div 
      data-testid="connectivity-dot" 
      class="connectivity-dot" 
      :class="{ connected: isConnected, disconnected: !isConnected }"
    ></div>
  </div>
</template>

<style scoped>
.topbar {
  height: 44px;
  background-color: var(--bg);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 var(--s4);
}

.app-name {
  color: var(--text);
  font-size: 13px;
  font-weight: 500;
}

.connectivity-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background-color: var(--border);
}

.connectivity-dot.connected {
  background-color: var(--accent-fg);
  animation: pulse 2s infinite;
}

.connectivity-dot.disconnected {
  background-color: var(--border);
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

/* Focus state for keyboard navigation */
.topbar:focus {
  outline: 2px solid var(--accent-fg);
  outline-offset: -2px;
}
</style>
