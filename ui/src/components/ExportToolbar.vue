<script setup>
import { ref, inject } from 'vue'

const props = defineProps({
  transcript: {
    type: Object,
    default: null
  },
  metadata: {
    type: Object,
    default: null
  },
  paragraphs: {
    type: String,
    default: null
  }
})

// Inject speaker display mapping
const speakerDisplayMapping = inject('speakerDisplayMapping', null)

const selectedFormat = ref('TXT')
const copySuccess = ref(false)

// Helper to get display name
function getDisplayName(speakerId) {
  if (speakerDisplayMapping?.value) {
    return speakerDisplayMapping.value.getDisplayName(speakerId)
  }
  return speakerId
}

function formatTimestamp(seconds) {
  if (seconds === null || seconds === undefined) return '--:--:--.---'
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  const s = seconds % 60
  const ms = Math.round((s % 1) * 1000)
  return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}:${Math.floor(s).toString().padStart(2, '0')},${ms.toString().padStart(3, '0')}`
}

function exportToJson() {
  const segments = props.transcript?.segments || []
  return JSON.stringify(segments, null, 2)
}

function exportToSrt() {
  const segments = props.transcript?.segments || []
  const lines = []
  
  segments.forEach((seg, idx) => {
    const startTs = formatTimestamp(seg.start)
    const endTs = formatTimestamp(seg.end)
    const speakerLabel = getDisplayName(seg.speaker)
    
    lines.push(idx + 1)
    lines.push(`${startTs} --> ${endTs}`)
    lines.push(`${speakerLabel}: ${seg.text || ''}`)
    lines.push('')
  })
  
  return lines.join('\n').trim()
}

function exportToText() {
  const SEPARATOR = '='.repeat(70)
  const gpu = props.metadata?.gpu || {}
  const peakVram = gpu.peak_vram_gb ? gpu.peak_vram_gb.toFixed(2) + ' GB' : 'N/A'
  
  const header = [
    `Transcription: ${props.metadata?.filename || 'unknown'}`,
    `Model        : ${props.metadata?.model || 'unknown'}`,
    `Duration     : ${props.metadata?.duration ? (props.metadata.duration / 60).toFixed(1) : '0.0'} min`,
    `Generated in : ${props.metadata?.processing_time ? props.metadata.processing_time.toFixed(1) : '0.0'} seconds`,
    '',
    SEPARATOR,
    '',
  ].join('\n')
  
  let content = props.paragraphs || ''
  if (speakerDisplayMapping?.value && content) {
    content = content.replace(
      /([A-Z0-9_]+):/g,
      (match, speakerId) => {
        const displayName = getDisplayName(speakerId)
        return `${displayName}:`
      }
    )
  }
  
  const footer = [
    '',
    SEPARATOR,
    `Peak VRAM: ${peakVram}`,
    '',
  ].join('\n')
  
  return header + content + footer
}

function getExportContent() {
  switch (selectedFormat.value) {
    case 'JSON':
      return exportToJson()
    case 'SRT':
      return exportToSrt()
    case 'TXT':
    default:
      return exportToText()
  }
}

function getFilename() {
  const originalFilename = props.metadata?.filename || 'transcript'
  const baseName = originalFilename.replace(/\.[^.]+$/, '')
  const timestamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19)
  const fallbackName = `transcript-${timestamp}`
  
  const name = baseName !== 'transcript' && baseName !== 'unknown' ? baseName : fallbackName
  
  switch (selectedFormat.value) {
    case 'JSON':
      return `${name}.json`
    case 'SRT':
      return `${name}.srt`
    case 'TXT':
    default:
      return `${name}.txt`
  }
}

function downloadExport() {
  const content = getExportContent()
  const filename = getFilename()
  const blob = new Blob([content], { type: 'text/plain' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

async function copyToClipboard() {
  const content = getExportContent()
  try {
    await navigator.clipboard.writeText(content)
    copySuccess.value = true
    setTimeout(() => {
      copySuccess.value = false
    }, 2000)
  } catch (err) {
    const textarea = document.createElement('textarea')
    textarea.value = content
    textarea.style.position = 'fixed'
    textarea.style.opacity = '0'
    document.body.appendChild(textarea)
    textarea.select()
    document.execCommand('copy')
    document.body.removeChild(textarea)
    copySuccess.value = true
    setTimeout(() => {
      copySuccess.value = false
    }, 2000)
  }
}

function handleCopy() {
  copyToClipboard()
}

function handleDownload() {
  downloadExport()
}
</script>

<template>
  <div data-testid="export-toolbar" class="export-toolbar">
    <select 
      v-model="selectedFormat" 
      data-testid="format-select"
      class="format-select"
    >
      <option value="TXT">TXT</option>
      <option value="JSON">JSON</option>
      <option value="SRT">SRT</option>
    </select>
    <button 
      data-testid="copy-button" 
      class="copy-button"
      :class="{ 'copy-success': copySuccess }"
      @click="handleCopy"
    >
      <span>{{ copySuccess ? 'Copied' : 'Copy' }}</span>
    </button>
    <button 
      data-testid="download-button" 
      class="download-button"
      @click="handleDownload"
    >
      Download
    </button>
  </div>
</template>

<style scoped>
.export-toolbar {
  display: flex;
  align-items: center;
  gap: var(--s3);
  padding-bottom: var(--s4);
  border-bottom: 1px solid var(--border);
  margin-bottom: var(--s4);
}

.format-select {
  background: var(--surface);
  color: var(--text);
  border: 1px solid var(--border);
  font-size: 12px;
  padding: var(--s1) var(--s2);
  border-radius: var(--radius-sm);
}

.copy-button {
  background: transparent;
  border: 1px solid var(--border);
  color: var(--text-dim);
  padding: var(--s1) var(--s2);
  cursor: pointer;
}

.copy-button:hover {
  border-color: var(--accent);
  color: var(--text);
}

.copy-button.copy-success {
  border-color: var(--accent);
  color: var(--text);
}

.copy-button:focus {
  outline: 2px solid var(--accent-fg);
  outline-offset: 2px;
}

.download-button {
  background: var(--accent);
  color: var(--accent-fg);
  border: none;
  padding: var(--s1) var(--s2);
  cursor: pointer;
}

.download-button:hover {
  background: #4a6b4d;
}

.download-button:focus {
  outline: 2px solid var(--accent-fg);
  outline-offset: 2px;
}

.format-select:focus {
  outline: 2px solid var(--accent-fg);
  outline-offset: 2px;
}
</style>
