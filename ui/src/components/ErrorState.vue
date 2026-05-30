<script setup>
import ResultState from './ResultState.vue'

const props = defineProps({
  error: {
    type: String,
    required: true
  },
  partialTranscript: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['retry'])

function handleRetry() {
  emit('retry')
}
</script>

<template>
  <div 
    data-testid="error-state"
    class="error-state text-center"
    style="max-width: 480px; margin: var(--s7) auto;"
  >
    <!-- Error message -->
    <div 
      data-testid="error-message"
      class="error-message"
      style="color: var(--text-dim); font-size: 14px; line-height: 1.6;"
    >
      {{ error }}
    </div>

    <!-- Sub-message for partial transcript -->
    <div 
      v-if="partialTranscript"
      data-testid="partial-message"
      style="font-size: 12px; color: var(--text-muted); margin-top: var(--s2);"
    >
      Partial transcript available
    </div>

    <!-- Partial transcript display -->
    <ResultState 
      v-if="partialTranscript" 
      :partialTranscript="partialTranscript" 
      data-testid="partial-transcript"
    />

    <!-- CTA button -->
    <button 
      data-testid="cta-button"
      class="cta-button"
      @click="handleRetry"
      style="
        border: 1px solid var(--accent);
        color: var(--accent-fg);
        background: transparent;
        padding: 8px 20px;
        border-radius: 3px;
        cursor: pointer;
        margin-top: var(--s4);
      "
      @mouseover="$event.target.style.background = 'rgba(57,80,59,0.2)'"
      @mouseleave="$event.target.style.background = 'transparent'"
    >
      Drop a new file
    </button>
  </div>
</template>

<style scoped>
.error-state {
  width: 100%;
}

.error-message {
  margin-bottom: var(--s4);
}

.cta-button {
  transition: background var(--t-fast) ease;
  font-family: var(--font-sans);
  font-size: 14px;
}

.cta-button:hover {
  background: rgba(57, 80, 59, 0.2);
}

.text-center {
  text-align: center;
}
</style>
