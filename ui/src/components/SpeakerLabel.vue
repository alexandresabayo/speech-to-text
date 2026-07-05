<script setup>
import { ref, inject, computed } from 'vue'
import { COLOR_PALETTE } from '../utils/SpeakerRegistry'

const props = defineProps({
  speakerId: {
    type: String,
    required: true
  }
})

// Single registry replaces two separate injectables
const speakerRegistry = inject('speakerRegistry', null)

const speakerColor = computed(() => {
  return speakerRegistry?.value?.getColor(props.speakerId) ?? COLOR_PALETTE[0]
})

const isEditing = ref(false)
const editValue = ref('')
const escapePressed = ref(false)

function getDisplayName() {
  return speakerRegistry?.value?.getDisplayName(props.speakerId) ?? props.speakerId
}

function startEdit() {
  isEditing.value = true
  editValue.value = getDisplayName()
  escapePressed.value = false
}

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

function saveEdit() {
  speakerRegistry?.value?.rename(props.speakerId, editValue.value)
  isEditing.value = false
  escapePressed.value = false
}

function cancelEdit() {
  isEditing.value = false
  escapePressed.value = false
}

// blur fires right after Escape's keydown handler; escapePressed suppresses
// the resulting save so Escape discards the edit instead of committing it.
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
  font-family: var(--font-sans);
  font-size: 11px;
  font-weight: 500;
  cursor: pointer;
  transition: opacity var(--t-fast);
}

.speaker-name:hover {
  opacity: 0.65;
}

.speaker-name:focus {
  outline: none;
}

.speaker-edit-input {
  background: transparent;
  border: none;
  border-bottom: 1px solid var(--speaker-color, currentColor);
  color: var(--speaker-color, var(--text));
  font-family: var(--font-sans);
  font-size: 11px;
  font-weight: 500;
  padding: 0;
  outline: none;
  min-width: 60px;
}

.speaker-edit-input:focus {
  outline: none;
}
</style>

<template>
  <span class="speaker-label" data-testid="speaker-label">
    <span
      v-if="!isEditing"
      @click="startEdit"
      @keydown.enter="startEdit"
      class="speaker-name"
      :style="{ color: speakerColor }"
      tabindex="0"
      data-testid="speaker-name"
    >
      {{ getDisplayName() }}
    </span>
    <input
      v-else
      v-model="editValue"
      @keydown="handleKeydown"
      @blur="handleBlur"
      type="text"
      class="speaker-edit-input"
      :style="{ '--speaker-color': speakerColor }"
      data-testid="speaker-edit-input"
    />
  </span>
</template>
