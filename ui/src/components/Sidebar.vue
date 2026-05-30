<script setup>
import { ref, inject, onMounted, watch } from 'vue'
import SpeakerLabel from './SpeakerLabel.vue'

const props = defineProps({
  metadata: {
    type: Object,
    default: null
  },
  transcript: {
    type: Object,
    default: null
  },
  modelValue: {
    type: Boolean,
    default: true
  }
})

const emit = defineEmits(['update:modelValue'])

const isCollapsed = ref(props.modelValue)

function toggleCollapse() {
  isCollapsed.value = !isCollapsed.value
  emit('update:modelValue', isCollapsed.value)
}

// Default to collapsed (handled by parent via v-model)

// Watch for external changes to modelValue
watch(() => props.modelValue, (newVal) => {
  isCollapsed.value = newVal
})

const speakerDisplayMapping = inject('speakerDisplayMapping', null)
const colorAssignment = inject('colorAssignment', null)

function formatDuration(seconds) {
  if (seconds === null || seconds === undefined) return 'N/A'
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

function formatNumber(value, decimals = 1) {
  if (value === null || value === undefined) return 'N/A'
  return value.toFixed(decimals)
}

function formatModelName(model) {
  if (!model) return 'N/A'
  // Strip everything up to and including the last '/'
  const base = model.split('/').pop()
  // Replace hyphens with spaces
  const spaced = base.replace(/-/g, ' ')
  // Convert to title case
  return spaced.split(' ').map(word => 
    word.charAt(0).toUpperCase() + word.slice(1).toLowerCase()
  ).join(' ')
}

function getSpeakerIdsInOrder() {
  if (speakerDisplayMapping?.value && props.transcript?.segments) {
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

function getSpeakerColor(speakerId) {
  if (colorAssignment?.value) {
    return colorAssignment.value.getColor(speakerId)
  }
  return '#E3746C'
}

function getDisplayName(speakerId) {
  if (speakerDisplayMapping?.value) {
    return speakerDisplayMapping.value.getDisplayName(speakerId)
  }
  return speakerId
}

function isFirstOccurrence(speakerId) {
  return true
}
</script>

<template>
  <div 
    data-testid="sidebar" 
    class="sidebar"
    :class="{ 'collapsed': isCollapsed }"
    @click="isCollapsed && toggleCollapse"
  >
    <div class="sidebar-inner">
      <!-- Main Content - visible only when expanded -->
      <div v-show="!isCollapsed" style="flex: 1; overflow: auto;">
        <!-- Metadata Section - only show if metadata exists -->
        <div v-if="metadata" data-testid="metadata-section" style="padding: var(--s3); border-bottom: 1px solid var(--border);">
          <div 
            data-testid="metadata-title"
            style="color: var(--text-muted); font-size: 10px; letter-spacing: 0.08em; font-weight: 500; text-transform: uppercase; margin-bottom: var(--s2);"
          >
            Metadata
          </div>
          <div style="display: flex; flex-direction: column; gap: var(--s2);">
            <div data-testid="metadata-filename">
              <div style="color: var(--text-muted); font-size: 10px; letter-spacing: 0.05em;">Filename</div>
              <div style="color: var(--text-dim); margin-top: 2px;">{{ metadata?.filename || 'N/A' }}</div>
            </div>
            <div data-testid="metadata-model">
              <div style="color: var(--text-muted); font-size: 10px; letter-spacing: 0.05em;">Model</div>
              <div style="color: var(--text-dim); margin-top: 2px;">{{ formatModelName(metadata?.model) }}</div>
            </div>
            <div data-testid="metadata-duration">
              <div style="color: var(--text-muted); font-size: 10px; letter-spacing: 0.05em;">Duration</div>
              <div style="color: var(--text-dim); margin-top: 2px;">{{ formatDuration(metadata?.duration) }}</div>
            </div>
            <div data-testid="metadata-processing-time">
              <div style="color: var(--text-muted); font-size: 10px; letter-spacing: 0.05em;">Processing Time</div>
              <div style="color: var(--text-dim); margin-top: 2px;">{{ metadata?.processing_time ? formatNumber(metadata.processing_time, 1) + 's' : 'N/A' }}</div>
            </div>
            <div v-if="metadata?.gpu" data-testid="metadata-vram">
              <div style="color: var(--text-muted); font-size: 10px; letter-spacing: 0.05em;">Peak VRAM</div>
              <div style="color: var(--text-dim); margin-top: 2px;">{{ metadata.gpu.peak_vram_gb ? metadata.gpu.peak_vram_gb.toFixed(2) + ' GB' : 'N/A' }}</div>
            </div>
          </div>
        </div>

        <!-- Legend Section - only show if transcript exists -->
        <div v-if="transcript" data-testid="legend-section" style="padding: var(--s3);">
          <div 
            data-testid="legend-title"
            style="color: var(--text-muted); font-size: 10px; letter-spacing: 0.08em; font-weight: 500; text-transform: uppercase; margin-bottom: var(--s2);"
          >
            Legend
          </div>
          <div v-if="getSpeakerIdsInOrder().length === 0" style="color: var(--text-muted); font-style: italic;">
            No speakers found
          </div>
          <div v-else>
            <div
              v-for="speakerId in getSpeakerIdsInOrder()"
              :key="speakerId"
              data-testid="legend-item"
              style="margin-bottom: var(--s2); display: flex; align-items: center;"
            >
              <div
                style="width: 12px; height: 12px; border-radius: 2px; margin-right: var(--s2);"
                :style="{ backgroundColor: getSpeakerColor(speakerId) }"
              ></div>
              <SpeakerLabel
                :speakerId="speakerId"
                :isFirstOccurrence="isFirstOccurrence(speakerId)"
              />
            </div>
          </div>
        </div>
      </div>

      <!-- Collapse Toggle - always visible -->
      <button 
        data-testid="collapse-toggle"
        @click.stop="toggleCollapse"
        class="collapse-toggle"
        aria-label="Toggle sidebar"
      >
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M15 18l-6-6 6-6"/>
        </svg>
      </button>
    </div>
  </div>
</template>

<style scoped>
.sidebar {
  height: 100%;
  width: 100%;
  background: var(--surface);
  border-right: 1px solid var(--border);
  overflow: hidden;
  position: relative;
}

.sidebar-inner {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.collapse-toggle {
  position: absolute;
  bottom: 0;
  left: 0;
  width: 100%;
  padding: var(--s2);
  background: transparent;
  border: none;
  cursor: pointer;
  color: var(--text-muted);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 2;
  transition: color var(--t-fast);
}

.collapse-toggle:hover {
  color: var(--text);
}

.collapse-toggle:focus {
  outline: 2px solid var(--accent-fg);
  outline-offset: -2px;
}
</style>
