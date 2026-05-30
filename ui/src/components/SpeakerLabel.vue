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

<template>
  <span class="speaker-label" data-testid="speaker-label">
    <span v-if="!isEditing" @click="startEdit" style="cursor: pointer;">
      <span
        style="display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: 4px; vertical-align: middle;"
        :style="{ backgroundColor: speakerColor }"
        data-testid="speaker-color-dot"
      />
      <span v-if="isFirstOccurrence" style="margin-right: 2px;" data-testid="pencil-icon">✏️</span>
      <strong>{{ getDisplayName() }}</strong>
    </span>
    <input
      v-else
      v-model="editValue"
      @keydown="handleKeydown"
      @blur="handleBlur"
      type="text"
      style="font-weight: bold; font-size: inherit; width: auto; min-width: 60px;"
      data-testid="speaker-edit-input"
    />
  </span>
</template>
