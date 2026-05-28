<script setup>
const props = defineProps({
  displayNames: {
    type: Object,
    default: () => ({})
  }
})

// Generate consistent colors for each speaker
const speakerColors = {}
const predefinedColors = [
  '#FF6B6B', // Red
  '#4ECDC4', // Teal
  '#45B7D1', // Blue
  '#FFA07A', // Light Salmon
  '#98D8C8', // Light Teal
  '#87CEEB', // Sky Blue
  '#FFD93D', // Gold
  '#98FB98', // Pale Green
  '#FFB6C1', // Light Pink
  '#DDA0DD', // Plum
]

function getColor(speakerId) {
  if (!speakerColors[speakerId]) {
    const index = Object.keys(speakerColors).length % predefinedColors.length
    speakerColors[speakerId] = predefinedColors[index]
  }
  return speakerColors[speakerId]
}
</script>

<template>
  <div data-testid="legend-tab" style="font-size: 14px;">
    <div v-if="Object.keys(displayNames).length === 0" style="color: #888; font-style: italic;">
      No speakers found
    </div>
    <div v-else>
      <div 
        v-for="(displayName, speakerId) in displayNames" 
        :key="speakerId" 
        style="margin-bottom: 8px; display: flex; align-items: center;"
        data-testid="legend-item"
      >
        <div 
          style="width: 12px; height: 12px; border-radius: 2px; margin-right: 8px; background-color: getColor(speakerId);"
          :style="{ backgroundColor: getColor(speakerId) }"
        ></div>
        <span><strong>{{ displayName }}</strong></span>
        <span style="color: #888; margin-left: 8px; font-size: 12px;">{{ speakerId }}</span>
      </div>
    </div>
  </div>
</template>
