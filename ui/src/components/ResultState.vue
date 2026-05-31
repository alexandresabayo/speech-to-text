<script setup>
import { ref, watch, inject, computed } from 'vue'
import SpeakerLabel from './SpeakerLabel.vue'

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

// Inject speaker display mapping and color assignment
const speakerDisplayMapping = inject('speakerDisplayMapping', null)
const colorAssignment = inject('colorAssignment', null)

const paragraphsRef = ref(null)

// Use paragraphs provided via prop from SSE mode
watch(() => props.paragraphs, (p) => {
  if (p) {
    paragraphsRef.value = p
  }
}, { immediate: true })

// Format timestamp as HH:MM:SS
function formatTimestamp(seconds) {
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const secs = Math.floor(seconds % 60)
  return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
}

// Convert segments to paragraph format
const paragraphData = computed(() => {
  if (paragraphsRef.value) {
    // Parse paragraphs into lines
    const lines = paragraphsRef.value.split('\n').filter(line => line.trim())
    return lines.map(line => {
      // Match format: [timestamp] SPEAKER: text
      const match = line.match(/^\[([\d.]+)\]\s*([A-Z0-9_]+):\s*(.+)$/)
      if (match) {
        return {
          speaker: match[2],
          text: match[3],
          timestamp: parseFloat(match[1])
        }
      }
      return null
    }).filter(Boolean)
  }
  
  if (props.partialTranscript?.segments?.length > 0) {
    return props.partialTranscript.segments.map(seg => ({
      speaker: seg.speaker,
      text: seg.text || '[Processing audio...]',
      timestamp: seg.start
    }))
  }
  
  if (props.transcript?.segments?.length > 0) {
    return props.transcript.segments.map(seg => ({
      speaker: seg.speaker,
      text: seg.text || '[Processing audio...]',
      timestamp: seg.start
    }))
  }
  
  return []
})

// Track first occurrence for speaker label
function isFirstOccurrence(speakerId, index) {
  if (index === 0) return true
  for (let i = 0; i < index; i++) {
    if (paragraphData.value[i]?.speaker === speakerId) {
      return false
    }
  }
  return true
}
</script>

<template>
  <div data-testid="result-state" class="result-state">
    <h2 v-if="partialTranscript">Partial Transcript (Error occurred)</h2>
    <h2 v-else>Transcript</h2>
    
    <div v-if="paragraphData.length > 0" class="paragraphs-container">
      <div 
        v-for="(para, index) in paragraphData" 
        :key="index"
        data-testid="paragraph"
        class="paragraph-row"
      >
        <!-- Left column: Timestamp -->
        <div class="timestamp-cell">
          <span 
            v-if="para.timestamp !== null" 
            class="timestamp" 
            data-testid="timestamp"
          >
            {{ formatTimestamp(para.timestamp) }}
          </span>
          <span v-else class="timestamp-placeholder" data-testid="timestamp"></span>
        </div>
        
        <!-- Right column: Speaker + Text stacked -->
        <div class="content-cell">
          <div class="speaker-wrapper">
            <SpeakerLabel 
              :speakerId="para.speaker" 
              :isFirstOccurrence="isFirstOccurrence(para.speaker, index)"
            />
          </div>
          <span class="paragraph-text" data-testid="paragraph-text">
            {{ para.text }}
          </span>
        </div>
        
        <!-- Row separator (except last) -->
        <div v-if="index < paragraphData.length - 1" class="row-separator" data-testid="row-separator"></div>
      </div>
    </div>
    <div v-else>No transcript available</div>
  </div>
</template>

<style scoped>
.result-state {
  width: 100%;
}

.paragraphs-container {
  display: flex;
  flex-direction: column;
}

.paragraph-row {
  display: flex;
  gap: var(--s3);
  padding: var(--s4) 0;
  position: relative;
  animation: fadeUp 0.3s ease forwards;
}

.timestamp-cell {
  flex-shrink: 0;
  padding-top: 2px;
}

.timestamp {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--accent-fg);
  min-width: 56px;
}

.timestamp-placeholder {
  min-width: 56px;
}

.content-cell {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--s1);
}

.speaker-wrapper {
  display: inline-block;
}

.paragraph-text {
  font-size: 13px;
  line-height: 1.72;
  color: var(--text);
}

.row-separator {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 1px;
  background: var(--border);
  margin: 0 calc(-1 * var(--s4));
}

/* Focus states for interactive elements within ResultState */
.paragraph-row:focus {
  outline: none;
}

@keyframes fadeUp {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
