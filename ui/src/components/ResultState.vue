<script setup>
const props = defineProps({
  jobId: {
    type: String,
    required: false
  },
  transcript: {
    type: Object,
    default: null
  },
  paragraphs: {
    type: String,
    default: null
  },
  partialTranscript: {
    type: Object,
    default: null
  }
})

import { ref, watch } from 'vue'

const paragraphsRef = ref(null)

// If paragraphs are provided via prop (SSE mode), use them directly
// Otherwise fall back to fetching from API (legacy polling mode)
watch(() => props.paragraphs, (p) => {
  if (p) {
    paragraphsRef.value = p
  }
}, { immediate: true })

watch(() => props.transcript, async (newTranscript) => {
  if (newTranscript?.segments?.length > 0 && !props.paragraphs) {
    // Only fetch if we don't already have paragraphs from SSE
    const API_HOST = import.meta.env.VITE_API_HOST || 'http://localhost:8000'
    const response = await fetch(`${API_HOST}/api/jobs/${props.jobId}/paragraphs`)
    if (response.ok) {
      const data = await response.json()
      paragraphsRef.value = data.paragraphs
    }
  }
}, { immediate: true })

// Handle partial transcript from error events
watch(() => props.partialTranscript, (pt) => {
  if (pt && pt.segments && pt.segments.length > 0) {
    // Render partial transcript segments directly
    // We'll use the same rendering as regular segments but with a different style
    paragraphsRef.value = null // Clear any paragraphs
  }
}, { immediate: true })
</script>

<template>
  <div data-testid="result-state">
    <h2 v-if="partialTranscript">Partial Transcript (Error occurred)</h2>
    <h2 v-else>Transcript</h2>
    <div v-if="paragraphsRef" data-testid="paragraphs">
      <div 
        v-for="(para, index) in paragraphsRef.split('\n')" 
        :key="index"
        style="margin-bottom: 10px; padding: 8px; border-left: 3px solid #ddd;"
        v-html="para"
      />
    </div>
    <div v-else-if="partialTranscript?.segments?.length > 0" data-testid="segments">
      <div 
        v-for="(segment, index) in partialTranscript.segments" 
        :key="index"
        data-testid="segment"
        style="margin-bottom: 10px; padding: 8px; border-left: 3px solid #fcc; background: #fee;"
      >
        <strong>{{ segment.speaker }}</strong>: 
        <span v-if="segment.text">{{ segment.text }}</span>
        <span v-else style="color: #aaa; font-style: italic;">[Processing audio...]</span>
        <span style="color: #888; font-size: 0.8em; margin-left: 10px;">
          {{ segment.start.toFixed(1) }}s - {{ segment.end.toFixed(1) }}s
        </span>
      </div>
    </div>
    <div v-else-if="transcript?.segments" data-testid="segments">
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
    <div v-else>No transcript available</div>
  </div>
</template>
