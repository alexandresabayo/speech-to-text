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

function onFileSelected(event) {
  const files = event.target?.files
  if (!files || files.length === 0) return
  
  const audioFiles = Array.from(files).filter(isAudioFile)
  if (audioFiles.length > 0) {
    emit('file-dropped', audioFiles[0])
    // Reset the input so the same file can be selected again
    event.target.value = ''
  }
}

function triggerFileInput() {
  const fileInput = document.getElementById('dropzone-file-input')
  if (fileInput) {
    fileInput.click()
  }
}
</script>

<template>
  <div 
    data-testid="drop-zone"
    class="drop-zone"
    @drop.prevent="onDrop"
    @dragover.prevent="onDragOver"
  >
    <svg data-testid="upload-icon" xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
      <polyline points="17 8 12 3 7 8"/>
      <line x1="12" y1="3" x2="12" y2="15"/>
    </svg>
    
    <span data-testid="drop-text" class="drop-text">Drop audio or</span>
    <button data-testid="browse-link" class="browse-link" @click="triggerFileInput">
      Browse files
    </button>
    
    <div class="format-pills">
      <span data-testid="format-pill-.mp3" class="format-pill">.mp3</span>
      <span data-testid="format-pill-.wav" class="format-pill">.wav</span>
      <span data-testid="format-pill-.m4a" class="format-pill">.m4a</span>
      <span data-testid="format-pill-.ogg" class="format-pill">.ogg</span>
      <span data-testid="format-pill-.flac" class="format-pill">.flac</span>
    </div>
    
    <input 
      id="dropzone-file-input"
      type="file"
      accept=".wav,.flac,.ogg,.mp3,.m4a"
      class="hidden-file-input"
      @change="onFileSelected"
    />
  </div>
</template>

<style scoped>
.drop-zone {
  width: 100%;
  border: 1px dashed var(--border);
  padding: var(--s7);
  text-align: center;
  cursor: pointer;
  transition: all var(--t-fast);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--s3);
}

.drop-zone:hover {
  border: 1px dashed var(--accent);
  background-color: rgba(57, 80, 59, 0.15);
}

.drop-zone:focus {
  outline: 2px solid var(--accent-fg);
  outline-offset: 2px;
}

.drop-zone svg {
  color: var(--text-muted);
  width: 32px;
  height: 32px;
}

.drop-zone:hover svg {
  color: var(--accent-fg);
}

.drop-text {
  color: var(--text);
  font-size: 16px;
}

.browse-link {
  color: var(--accent-fg);
  background: none;
  border: none;
  font-family: var(--font-sans);
  font-size: 16px;
  cursor: pointer;
  padding: 0;
  text-decoration: none;
  display: inline;
}

.browse-link:hover {
  text-decoration: underline;
}

.browse-link:focus {
  outline: 2px solid var(--accent-fg);
  outline-offset: 2px;
}

.format-pills {
  display: flex;
  gap: var(--s2);
  flex-wrap: wrap;
  justify-content: center;
  margin-top: var(--s2);
}

.format-pill {
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--text-muted);
  background-color: var(--surface);
  padding: var(--s1) var(--s2);
  border-radius: var(--radius-sm);
}

.hidden-file-input {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}
</style>
