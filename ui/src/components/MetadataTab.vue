<script setup>
const props = defineProps({
  metadata: {
    type: Object,
    required: true
  }
})

// Duplicated in Sidebar.vue and ProcessingState.vue — keep in sync
function formatNumber(value, decimals = 1) {
  if (value === null || value === undefined) return 'N/A'
  return value.toFixed(decimals)
}

// Duplicated in Sidebar.vue and ProcessingState.vue — keep in sync
function formatDuration(seconds) {
  if (seconds === null || seconds === undefined) return 'N/A'
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}
</script>

<template>
  <div data-testid="metadata-tab" class="metadata-tab">
    <div class="metadata-row">
      <span class="metadata-label">Filename:</span>
      <span class="metadata-value">{{ metadata.filename || 'N/A' }}</span>
    </div>
    <div class="metadata-row">
      <span class="metadata-label">Model:</span>
      <span class="metadata-value">{{ metadata.model || 'N/A' }}</span>
    </div>
    <div class="metadata-row">
      <span class="metadata-label">Duration:</span>
      <span class="metadata-value">{{ formatDuration(metadata.duration) }}</span>
    </div>
    <div class="metadata-row">
      <span class="metadata-label">Processing Time:</span>
      <span class="metadata-value">{{ formatNumber(metadata.processing_time, 1) }} seconds</span>
    </div>
    <div v-if="metadata.gpu" class="metadata-section-gpu">
      <div class="metadata-row">
        <span class="metadata-label">GPU:</span>
        <span class="metadata-value">{{ metadata.gpu.device_name || 'CPU' }}</span>
      </div>
      <div class="metadata-row">
        <span class="metadata-label">Peak VRAM:</span>
        <span class="metadata-value">{{ metadata.gpu.peak_vram_gb ? metadata.gpu.peak_vram_gb.toFixed(2) + ' GB' : 'N/A' }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.metadata-tab {
  font-size: 14px;
  line-height: 1.6;
}

.metadata-row {
  margin-bottom: var(--s2);
}

.metadata-label {
  color: var(--text-muted);
  font-weight: 500;
}

.metadata-value {
  color: var(--text-dim);
}

.metadata-section-gpu {
  margin-top: var(--s3);
  padding-top: var(--s2);
  border-top: 1px solid var(--border);
}
</style>
