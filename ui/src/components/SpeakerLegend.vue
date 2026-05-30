<script setup>
import { inject } from 'vue'
import SpeakerLabel from './SpeakerLabel.vue'

const props = defineProps({
  transcript: {
    type: Object,
    required: true
  }
})

// Inject the utilities from parent
const speakerDisplayMapping = inject('speakerDisplayMapping', null)
const colorAssignment = inject('colorAssignment', null)

// Get speaker IDs in first-appearance order
function getSpeakerIdsInOrder() {
  if (speakerDisplayMapping && props.transcript?.segments) {
    const seen = {}
    const order = []
    for (const seg of props.transcript.segments) {
      const speakerId = seg.speaker
      if (!seen[speakerId]) {
        seen[speakerId] = true
        order.push(speakerId)
      }
    }
    return order
  }
  return []
}

// Get color for a speaker
function getSpeakerColor(speakerId) {
  if (colorAssignment?.value) {
    return colorAssignment.value.getColor(speakerId)
  }
  // Fallback to a default color
  return '#E3746C'
}

// Get display name for a speaker
function getDisplayName(speakerId) {
  if (speakerDisplayMapping?.value) {
    return speakerDisplayMapping.value.getDisplayName(speakerId)
  }
  return speakerId
}

// Track first occurrences for pencil icon
const firstOccurrences = new Set()
if (props.transcript?.segments) {
  for (const seg of props.transcript.segments) {
    if (!firstOccurrences.has(seg.speaker)) {
      firstOccurrences.add(seg.speaker)
    }
  }
}

function isFirstOccurrence(speakerId) {
  // In legend, we show pencil icon for all entries to indicate they're editable
  return true
}
</script>

<template>
  <div data-testid="speaker-legend" style="font-size: 14px;">
    <div v-if="getSpeakerIdsInOrder().length === 0" style="color: #888; font-style: italic;">
      No speakers found
    </div>
    <div v-else>
      <div
        v-for="speakerId in getSpeakerIdsInOrder()"
        :key="speakerId"
        style="margin-bottom: 8px; display: flex; align-items: center;"
        data-testid="legend-item"
      >
        <div
          style="width: 12px; height: 12px; border-radius: 2px; margin-right: 8px; background-color: getSpeakerColor(speakerId);"
          :style="{ backgroundColor: getSpeakerColor(speakerId) }"
        ></div>
        <SpeakerLabel
          :speakerId="speakerId"
          :isFirstOccurrence="isFirstOccurrence(speakerId)"
        />
        <span style="color: #888; margin-left: 8px; font-size: 12px;" data-testid="raw-speaker-id">
          {{ speakerId }}
        </span>
      </div>
    </div>
  </div>
</template>
