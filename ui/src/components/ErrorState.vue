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
  >
    <!-- Error message -->
    <div 
      data-testid="error-message"
      class="error-message"
    >
      {{ error }}
    </div>

    <!-- Sub-message for partial transcript -->
    <div 
      v-if="partialTranscript"
      data-testid="partial-message"
      class="partial-message"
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
    >
      Drop a new file
    </button>
  </div>
</template>

<style scoped>
.error-state {
  width: 100%;
  max-width: 480px;
  margin: var(--s7) auto;
}

.error-message {
  color: var(--text-dim);
  font-size: 14px;
  line-height: 1.6;
  margin-bottom: var(--s4);
}

.partial-message {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: var(--s2);
}

.cta-button {
  border: 1px solid var(--accent);
  color: var(--accent-fg);
  background: transparent;
  padding: var(--s2) var(--s3);
  border-radius: var(--radius-sm);
  cursor: pointer;
  margin-top: var(--s4);
  transition: background var(--t-fast) ease;
  font-family: var(--font-sans);
  font-size: 14px;
}

.cta-button:hover {
  background: rgba(57, 80, 59, 0.2);
}

.cta-button:focus {
  outline: 2px solid var(--accent-fg);
  outline-offset: 2px;
}

.text-center {
  text-align: center;
}
</style>
