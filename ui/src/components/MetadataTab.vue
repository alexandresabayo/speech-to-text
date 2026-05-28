<script setup>
const props = defineProps({
  metadata: {
    type: Object,
    required: true
  }
})

function formatNumber(value, decimals = 1) {
  if (value === null || value === undefined) return 'N/A'
  return value.toFixed(decimals)
}

function formatDuration(seconds) {
  if (seconds === null || seconds === undefined) return 'N/A'
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}
</script>

<template>
  <div data-testid="metadata-tab" style="font-size: 14px; line-height: 1.6;">
    <div style="margin-bottom: 8px;">
      <strong>Filename:</strong> {{ metadata.filename || 'N/A' }}
    </div>
    <div style="margin-bottom: 8px;">
      <strong>Model:</strong> {{ metadata.model || 'N/A' }}
    </div>
    <div style="margin-bottom: 8px;">
      <strong>Duration:</strong> {{ formatDuration(metadata.duration) }}
    </div>
    <div style="margin-bottom: 8px;">
      <strong>Processing Time:</strong> {{ formatNumber(metadata.processing_time, 1) }} seconds
    </div>
    <div v-if="metadata.gpu" style="margin-top: 12px; padding-top: 8px; border-top: 1px solid #eee;">
      <div style="margin-bottom: 8px;">
        <strong>GPU:</strong> {{ metadata.gpu.device_name || 'CPU' }}
      </div>
      <div style="margin-bottom: 8px;">
        <strong>Peak VRAM:</strong> {{ metadata.gpu.peak_vram_gb ? metadata.gpu.peak_vram_gb.toFixed(2) + ' GB' : 'N/A' }}
      </div>
    </div>
  </div>
</template>
