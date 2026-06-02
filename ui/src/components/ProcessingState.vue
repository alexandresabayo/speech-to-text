<script setup>
import { computed, ref, onMounted, onUnmounted } from 'vue'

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

// Cycling verbs for loading states
const cyclingVerbs = [
  'Eavesdropping', 'Earwigging', 'Sussing', 'Sleuthing', 'Sniffing',
  'Triangulating', 'Fingerprinting', 'Clustering', 'Profiling', 'Untangling',
  'Distinguishing', 'Pinpointing', 'Scribbling', 'Jotting', 'Inscribing',
  'Etching', 'Chronicling', 'Penning', 'Rendering', 'Crystallizing',
  'Conjuring', 'Distilling', 'Weaving', 'Capturing'
]
const currentVerb = ref('This may take few minutes')
let verbInterval = null
let currentDelay = 15000

function getRandomVerb() {
  return cyclingVerbs[Math.floor(Math.random() * cyclingVerbs.length)]
}

function cycleVerb() {
  currentVerb.value = getRandomVerb()
  currentDelay += 1500
  if (verbInterval) clearInterval(verbInterval)
  verbInterval = setInterval(cycleVerb, currentDelay)
}

onMounted(() => {
  verbInterval = setInterval(cycleVerb, currentDelay)
})

onUnmounted(() => {
  if (verbInterval) clearInterval(verbInterval)
})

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

// Format model name for display (reused from Sidebar.vue logic)
function formatModelName(model) {
  if (!model) return 'N/A'
  const base = model.split('/').pop()
  const spaced = base.replace(/-/g, ' ')
  return spaced.split(' ').map(word =>
    word.charAt(0).toUpperCase() + word.slice(1).toLowerCase()
  ).join(' ')
}

// Format language name for display (capitalize first letter)
function formatLanguage(lang) {
  if (!lang) return 'N/A'
  return lang.charAt(0).toUpperCase() + lang.slice(1).toLowerCase()
}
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
        :style="{ '--bar-scale': height / 32, animationDelay: `${index * 60}ms` }"
      ></div>
    </div>

    <!-- Status labels -->
    <div class="status-section">
      <div class="status-row">
        <div data-testid="live-dot" class="live-dot"></div>
        <div v-if="currentStepLabel" data-testid="step-label" class="step-label">
          {{ currentStepLabel }}
        </div>
      </div>
      <div v-if="!chunkDisplay && (currentStepLabel === 'Speaker detection' || currentStepLabel === 'Transcribing')" class="status-row">
        <span data-testid="step-subtitle" class="step-subtitle">{{ currentVerb }}...</span>
      </div>
      <div v-if="chunkDisplay" class="status-row">
        <div data-testid="chunk-label" class="chunk-label">
          {{ chunkDisplay }}
        </div>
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

    <!-- Settings display (read-only) -->
    <div class="settings">
      <div data-testid="settings-model" class="setting-row">
        <span class="setting-label">Model</span>
        <span class="setting-value">{{ formatModelName(settings.model) || 'Whisper Large V3 Turbo' }}</span>
      </div>
      <div data-testid="settings-language" class="setting-row">
        <span class="setting-label">Language</span>
        <span class="setting-value">{{ formatLanguage(settings.language) || 'English' }}</span>
      </div>
      <div data-testid="settings-speakers" class="setting-row">
        <span class="setting-label">Speakers</span>
        <span class="setting-value">{{ settings.numSpeakers || 2 }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.processing-state {
  min-height: 70vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--s4);
  width: 100%;
  padding: var(--s7);
}

/* Waveform */
.waveform {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--s1);
  height: 48px;
}

.waveform-bar {
  width: 2px;
  height: 32px;
  background-color: var(--border);
  border-radius: 1px;
  transform-origin: bottom;
  animation: wave 1.5s ease-in-out infinite;
}

@keyframes wave {
  0%, 100% {
    transform: scaleY(var(--bar-scale, 0.4));
    background-color: var(--border);
  }
  50% {
    transform: scaleY(1);
    background-color: var(--accent-fg);
  }
}

/* Status section */
.status-section {
  display: flex;
  flex-direction: column;
  gap: var(--s2);
}

.status-row {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--s2);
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

.step-label {
  color: var(--accent-fg);
  font-size: 11px;
  letter-spacing: 0.05em;
}

.chunk-label {
  color: var(--text-muted);
  font-family: var(--font-mono);
  font-size: 10px;
}

.step-subtitle {
  color: var(--text-muted);
  font-size: 10px;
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
  width: 100%;
  max-width: 400px;
}

.setting-row {
  display: flex;
  justify-content: space-between;
}

.setting-label {
  font-size: 10px;
  color: var(--text-muted);
}

.setting-value {
  font-size: 11px;
  font-weight: 500;
  color: var(--text-dim);
}
</style>