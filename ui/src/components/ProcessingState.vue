<script setup>
import { computed } from 'vue'

const props = defineProps({
  currentStep: { type: Number, default: null },
  currentStepLabel: { type: String, default: null },
  currentChunk: { type: Number, default: null },
  totalChunks: { type: Number, default: null },
  chunkElapsed: { type: Number, default: null },
  chunkDuration: { type: Number, default: null },
  settings: { type: Object, default: () => ({}) }
})

// Generate random heights for waveform bars (8-32px)
function getRandomHeight() {
  return Math.floor(Math.random() * 25) + 8
}

// Generate 20 random heights
const waveformHeights = computed(() => {
  return Array.from({ length: 20 }, () => getRandomHeight())
})

// Calculate progress percentage
const progressPercentage = computed(() => {
  if (props.currentChunk === null || props.totalChunks === null || props.totalChunks === 0) {
    return 0
  }
  return Math.min(100, Math.max(0, Math.round((props.currentChunk + 1) / props.totalChunks * 100)))
})

// Format time display
function formatTime(seconds) {
  if (seconds === null) return ''
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

// Format chunk display
const chunkDisplay = computed(() => {
  if (props.currentChunk === null || props.totalChunks === null) return null
  const displayCurrent = props.currentChunk + 1
  return `chunk ${displayCurrent} / ${props.totalChunks} · ${formatTime(props.chunkElapsed)} / ${formatTime(props.chunkDuration)}`
})
</script>

<template>
  <div data-testid="processing-state" class="processing-state">
    <!-- Waveform -->
    <div class="waveform">
      <div 
        v-for="(height, index) in waveformHeights" 
        :key="index" 
        data-testid="waveform-bar"
        class="waveform-bar"
        :style="{ height: `${height}px`, animationDelay: `${index * 60}ms` }"
      ></div>
    </div>
    
    <!-- Live dot and labels -->
    <div class="status-section">
      <div data-testid="live-dot" class="live-dot"></div>
      
      <div class="labels">
        <span 
          v-if="currentStepLabel" 
          data-testid="step-label" 
          class="step-label"
        >
          {{ currentStepLabel }}
        </span>
        <span 
          v-if="chunkDisplay" 
          data-testid="chunk-label" 
          class="chunk-label"
        >
          {{ chunkDisplay }}
        </span>
      </div>
    </div>
    
    <!-- Progress bar -->
    <div data-testid="progress-bar" class="progress-bar">
      <div 
        data-testid="progress-bar-fill" 
        class="progress-bar-fill"
        :style="{ width: `${progressPercentage}%` }"
      ></div>
    </div>
    
    <!-- Settings display -->
    <div v-if="settings.model || settings.language || settings.speakers" class="settings">
      <div v-if="settings.model" data-testid="settings-model" class="setting-row">
        <span class="setting-label">Model</span>
        <span class="setting-value">{{ settings.model }}</span>
      </div>
      <div v-if="settings.language" data-testid="settings-language" class="setting-row">
        <span class="setting-label">Language</span>
        <span class="setting-value">{{ settings.language }}</span>
      </div>
      <div v-if="settings.speakers" data-testid="settings-speakers" class="setting-row">
        <span class="setting-label">Speakers</span>
        <span class="setting-value">{{ settings.speakers }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.processing-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--s4);
  width: 100%;
  padding: var(--s7);
}

/* Waveform */
.waveform {
  display: flex;
  align-items: flex-end;
  justify-content: center;
  gap: 4px;
  height: 48px;
}

.waveform-bar {
  width: 2px;
  background-color: var(--border);
  border-radius: 1px;
  animation: wave 1.5s ease-in-out infinite;
}

.waveform-bar:nth-child(odd) {
  animation-delay: 0ms;
}

@keyframes wave {
  0%, 100% {
    transform: scaleY(1);
    background-color: var(--border);
  }
  50% {
    transform: scaleY(0.6);
    background-color: var(--accent-fg);
  }
}

/* Status section */
.status-section {
  display: flex;
  align-items: center;
  gap: var(--s3);
}

.live-dot {
  width: 8px;
  height: 8px;
  background-color: var(--accent-fg);
  border-radius: 50%;
  animation: pulse 1s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.5;
    transform: scale(1.3);
  }
}

.labels {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}

.step-label {
  color: var(--accent-fg);
  font-size: 11px;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}

.chunk-label {
  color: var(--text-muted);
  font-family: var(--font-mono);
  font-size: 10px;
  margin-top: 2px;
}

/* Progress bar */
.progress-bar {
  width: 100%;
  max-width: 400px;
  height: 2px;
  background-color: var(--border);
  overflow: hidden;
}

.progress-bar-fill {
  height: 100%;
  background-color: #4a6b4d;
  transition: width 300ms ease;
}

/* Settings */
.settings {
  display: flex;
  flex-direction: column;
  gap: var(--s2);
  font-size: 10px;
}

.setting-row {
  display: flex;
  gap: var(--s3);
}

.setting-label {
  color: var(--text-muted);
}

.setting-value {
  color: var(--text-dim);
}
</style>
