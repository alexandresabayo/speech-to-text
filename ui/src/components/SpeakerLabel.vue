<script setup>
import { ref, inject, computed } from 'vue'

const props = defineProps({
  speakerId: {
    type: String,
    required: true
  },
  isFirstOccurrence: {
    type: Boolean,
    default: false
  }
})

// Inject the speaker display mapping and color assignment from parent
const speakerDisplayMapping = inject('speakerDisplayMapping', null)
const colorAssignment = inject('colorAssignment', null)

// Computed color for this speaker
const speakerColor = computed(() => {
  if (colorAssignment?.value) {
    return colorAssignment.value.getColor(props.speakerId)
  }
  // Fallback to a default color
  return '#E3746C'
})

// Local state for edit mode
const isEditing = ref(false)
const editValue = ref('')
const escapePressed = ref(false)
const hovering = ref(false)

// Hover styles
const hoverStyles = computed(() => {
  if (hovering.value) {
    return {
      textDecoration: 'underline',
      color: 'var(--text)'
    }
  }
  return {}
})

// Get display name from mapping
function getDisplayName() {
  if (speakerDisplayMapping?.value) {
    return speakerDisplayMapping.value.getDisplayName(props.speakerId)
  }
  return props.speakerId
}

// Start editing
function startEdit() {
  isEditing.value = true
  editValue.value = getDisplayName()
  escapePressed.value = false
}

// Handle keydown events
function handleKeydown(event) {
  if (event.key === 'Enter') {
    saveEdit()
    event.preventDefault()
  } else if (event.key === 'Escape') {
    escapePressed.value = true
    cancelEdit()
    event.preventDefault()
  }
}

// Save the edit
function saveEdit() {
  if (speakerDisplayMapping?.value) {
    speakerDisplayMapping.value.renameSpeaker(props.speakerId, editValue.value)
  }
  isEditing.value = false
  escapePressed.value = false
}

// Cancel the edit
function cancelEdit() {
  isEditing.value = false
  escapePressed.value = false
}

// Handle blur (save on blur, unless Escape was pressed)
function handleBlur() {
  if (!escapePressed.value) {
    saveEdit()
  }
  escapePressed.value = false
}
</script>

<style scoped>
.speaker-label {
  display: inline;
}

.speaker-name {
  cursor: pointer;
  text-decoration: none;
  color: var(--text-dim);
  font-size: 10px;
  font-weight: 500;
  letter-spacing: 0.05em;
  text-transform: lowercase;
}

.speaker-name:focus {
  outline: 2px solid var(--accent-fg);
  outline-offset: 2px;
}

.speaker-color-dot {
  display: inline-block;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  margin-right: var(--s1);
  vertical-align: middle;
}

.speaker-edit-input {
  background: transparent;
  border: none;
  border-bottom: 1px solid var(--accent);
  color: var(--text);
  font: inherit;
  padding: 0;
  outline: none;
  width: auto;
  min-width: 60px;
}

.speaker-edit-input:focus {
  outline: 2px solid var(--accent-fg);
  outline-offset: 2px;
}
</style>

<template>
  <span class="speaker-label" data-testid="speaker-label">
    <span 
      v-if="!isEditing" 
      @click="startEdit" 
      class="speaker-name"
      @mouseover="hovering = true" 
      @mouseleave="hovering = false" 
      :style="hoverStyles"
      tabindex="0"
      @keydown.enter="startEdit"
    >
      <span
        class="speaker-color-dot"
        :style="{ backgroundColor: speakerColor }"
        data-testid="speaker-color-dot"
      />
      {{ getDisplayName() }}
    </span>
    <input
      v-else
      v-model="editValue"
      @keydown="handleKeydown"
      @blur="handleBlur"
      type="text"
      class="speaker-edit-input"
      data-testid="speaker-edit-input"
    />
  </span>
</template>
