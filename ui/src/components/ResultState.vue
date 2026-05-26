<script setup>
const props = defineProps({
  transcript: {
    type: Object,
    default: null
  }
})
</script>

<template>
  <div data-testid="result-state">
    <h2>Transcript</h2>
    <div v-if="transcript && transcript.segments">
      <div 
        v-for="(segment, index) in transcript.segments" 
        :key="index"
        data-testid="segment"
        style="margin-bottom: 10px; padding: 8px; border-left: 3px solid #ddd;"
      >
        <strong>{{ segment.speaker }}</strong>: 
        <span v-if="segment.text">{{ segment.text }}</span>
        <span v-else style="color: #aaa; font-style: italic;">[Processing audio...]</span>
        <span style="color: #888; font-size: 0.8em; margin-left: 10px;">
          {{ segment.start.toFixed(1) }}s - {{ segment.end.toFixed(1) }}s
        </span>
      </div>
    </div>
    <div v-else>
      No transcript available
    </div>
  </div>
</template>
