<script setup>
const ALLOWED_EXTENSIONS = new Set(['.wav', '.flac', '.ogg', '.mp3', '.m4a'])

const emit = defineEmits(['file-dropped'])

function isAudioFile(file) {
  const extension = file.name.slice(file.name.lastIndexOf('.')).toLowerCase()
  return ALLOWED_EXTENSIONS.has(extension)
}

function onDrop(event) {
  event.preventDefault()
  event.stopPropagation()
  const files = event.dataTransfer?.files
  if (!files || files.length === 0) return
  
  const audioFiles = Array.from(files).filter(isAudioFile)
  if (audioFiles.length > 0) {
    emit('file-dropped', audioFiles[0])
  }
}

function onDragOver(event) {
  event.preventDefault()
  event.stopPropagation()
}
</script>

<template>
  <div 
    data-testid="drop-zone"
    @drop.prevent="onDrop"
    @dragover.prevent="onDragOver"
    style="border: 2px dashed #ccc; padding: 40px; text-align: center;"
  >
    Drop audio file here (WAV, FLAC, OGG, MP3, M4A)
  </div>
</template>
