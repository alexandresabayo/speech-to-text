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

// Inject speaker display mapping
const speakerDisplayMapping = inject('speakerDisplayMapping', null)

const paragraphsRef = ref(null)

// Use paragraphs provided via prop from SSE mode
watch(() => props.paragraphs, (p) => {
  if (p) {
    paragraphsRef.value = p
  }
}, { immediate: true })

// Parse paragraphs into speaker-text pairs for interactive rendering
const paragraphLines = computed(() => {
  if (!paragraphsRef.value) return []
  return paragraphsRef.value.split('\n').filter(line => line.trim())
})

// Track which line indices are first occurrences for pencil icon
// Array: isFirstOccurrence[index] = true if line at index is first for its speaker
const paragraphFirstOccurrenceFlags = computed(() => {
  const flags = []
  const seen = new Set()
  for (let i = 0; i < paragraphLines.value.length; i++) {
    const line = paragraphLines.value[i]
    const match = line.match(/^([A-Z0-9_]+):/)
    if (match) {
      const speakerId = match[1]
      flags[i] = !seen.has(speakerId)
      seen.add(speakerId)
    } else {
      flags[i] = false
    }
  }
  return flags
})

function isParagraphFirstOccurrence(lineIndex) {
  return paragraphFirstOccurrenceFlags.value[lineIndex] === true
}

// Handle partial transcript from error events
watch(() => props.partialTranscript, (pt) => {
  if (pt && pt.segments && pt.segments.length > 0) {
    // Render partial transcript segments directly
    // We'll use the same rendering as regular segments but with a different style
    paragraphsRef.value = null // Clear any paragraphs
  }
}, { immediate: true })

// Track which speakers have been seen to identify first occurrences
const seenSpeakers = ref(new Set())

// Compute first occurrence flags for transcript segments
function getFirstOccurrenceFlags(segments) {
  const firstOccurrences = new Set()
  const seen = new Set()
  if (segments) {
    for (const seg of segments) {
      if (!seen.has(seg.speaker)) {
        seen.add(seg.speaker)
        firstOccurrences.add(seg.speaker)
      }
    }
  }
  return firstOccurrences
}

// Track first occurrences for transcript and partial transcript
const transcriptFirstOccurrences = computed(() => {
  return getFirstOccurrenceFlags(props.transcript?.segments)
})

const partialFirstOccurrences = computed(() => {
  return getFirstOccurrenceFlags(props.partialTranscript?.segments)
})

// Check if a speaker is first occurrence
function isFirstOccurrence(speakerId, segments) {
  const firstOccs = getFirstOccurrenceFlags(segments)
  return firstOccs.has(speakerId)
}
</script>

<template>
  <div data-testid="result-state">
    <h2 v-if="partialTranscript">Partial Transcript (Error occurred)</h2>
    <h2 v-else>Transcript</h2>
    <div v-if="paragraphsRef" data-testid="paragraphs">
      <div 
        v-for="(line, index) in paragraphLines" 
        :key="index"
        style="margin-bottom: 10px; padding: 8px; border-left: 3px solid #ddd;"
      >
        <template v-if="line">
          <!-- Extract speaker ID from line (format: "SPEAKER_00: text") -->
          <SpeakerLabel
            v-if="line.match(/^([A-Z0-9_]+):/)"
            :speakerId="line.match(/^([A-Z0-9_]+):/)[1]"
            :isFirstOccurrence="isParagraphFirstOccurrence(index)"
          />:
          {{ line.replace(/^([A-Z0-9_]+):\s*/, '') }}
        </template>
      </div>
    </div>
    <div v-else-if="partialTranscript?.segments?.length > 0" data-testid="segments">
      <div 
        v-for="(segment, index) in partialTranscript.segments" 
        :key="index"
        data-testid="segment"
        style="margin-bottom: 10px; padding: 8px; border-left: 3px solid #fcc; background: #fee;"
      >
        <SpeakerLabel
          :speakerId="segment.speaker"
          :isFirstOccurrence="isFirstOccurrence(segment.speaker, partialTranscript.segments)"
        />: 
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
        <SpeakerLabel
          :speakerId="segment.speaker"
          :isFirstOccurrence="isFirstOccurrence(segment.speaker, transcript.segments)"
        />: 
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
