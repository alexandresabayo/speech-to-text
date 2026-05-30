<script setup>
import { ref, inject } from 'vue'

const props = defineProps({
  metadata: {
    type: Object,
    required: true
  },
  transcript: {
    type: Object,
    required: true
  },
  paragraphs: {
    type: String,
    default: null
  }
})

// Inject speaker display mapping
const speakerDisplayMapping = inject('speakerDisplayMapping')

// Helper to get display name
function getDisplayName(speakerId) {
  if (speakerDisplayMapping?.value) {
    return speakerDisplayMapping.value.getDisplayName(speakerId)
  }
  return speakerId
}

const selectedFormat = ref('txt')
const copySuccess = ref(false)

function formatTimestamp(seconds) {
  if (seconds === null || seconds === undefined) return '--:--:--.---'
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  const s = seconds % 60
  const ms = Math.round((s % 1) * 1000)
  return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}:${Math.floor(s).toString().padStart(2, '0')},${ms.toString().padStart(3, '0')}`
}

function exportToJson() {
  // Flat list of segments with raw speaker IDs (ADR-0003 compliant)
  const segments = props.transcript.segments || []
  return JSON.stringify(segments, null, 2)
}

function exportToSrt() {
  const segments = props.transcript.segments || []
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
  const gpu = props.metadata.gpu || {}
  const peakVram = gpu.peak_vram_gb ? gpu.peak_vram_gb.toFixed(2) + ' GB' : 'N/A'
  
  const header = [
    `Transcription: ${props.metadata.filename || 'unknown'}`,
    `Model        : ${props.metadata.model || 'unknown'}`,
    `Duration     : ${props.metadata.duration ? (props.metadata.duration / 60).toFixed(1) : '0.0'} min`,
    `Generated in : ${props.metadata.processing_time ? props.metadata.processing_time.toFixed(1) : '0.0'} seconds`,
    '',
    SEPARATOR,
    '',
  ].join('\n')
  
  // Apply display name mapping to paragraphs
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
    case 'json':
      return exportToJson()
    case 'srt':
      return exportToSrt()
    case 'txt':
    default:
      return exportToText()
  }
}

function getFilename() {
  // Use original filename from metadata if available
  const originalFilename = props.metadata.filename || 'transcript'
  // Remove extension and add new one
  const baseName = originalFilename.replace(/\.[^.]+$/, '')
  const timestamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19)
  const fallbackName = `transcript-${timestamp}`
  
  const name = baseName !== 'transcript' && baseName !== 'unknown' ? baseName : fallbackName
  
  switch (selectedFormat.value) {
    case 'json':
      return `${name}.json`
    case 'srt':
      return `${name}.srt`
    case 'txt':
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
    // Fallback for older browsers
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
</script>

<template>
  <div data-testid="exports-tab">
    <div style="margin-bottom: 15px;">
      <label style="margin-right: 10px; font-size: 14px;">
        <strong>Format:</strong>
      </label>
      <select 
        v-model="selectedFormat" 
        style="padding: 5px; font-size: 14px; border-radius: 3px; border: 1px solid #ccc;"
        data-testid="format-select"
      >
        <option value="txt">TXT (Plain Text)</option>
        <option value="json">JSON (Canonical)</option>
        <option value="srt">SRT (Subtitles)</option>
      </select>
    </div>
    
    <div style="display: flex; gap: 10px; margin-bottom: 10px;">
      <button 
        @click="copyToClipboard"
        style="padding: 8px 16px; background: #4CAF50; color: white; border: none; border-radius: 3px; cursor: pointer; font-size: 14px;"
        data-testid="copy-button"
      >
        {{ copySuccess ? '✓ Copied!' : 'Copy to Clipboard' }}
      </button>
      <button 
        @click="downloadExport"
        style="padding: 8px 16px; background: #2196F3; color: white; border: none; border-radius: 3px; cursor: pointer; font-size: 14px;"
        data-testid="download-button"
      >
        Download {{ selectedFormat.toUpperCase() }}
      </button>
    </div>
    
    <div style="font-size: 12px; color: #666; margin-top: 10px;">
      <p v-if="selectedFormat === 'txt'" style="margin: 5px 0;">
        Plain text format with metadata header and footer. Matches prototype output.
      </p>
      <p v-if="selectedFormat === 'json'" style="margin: 5px 0;">
        Canonical JSON format (ADR-0003). Flat list of segments with raw speaker IDs.
      </p>
      <p v-if="selectedFormat === 'srt'" style="margin: 5px 0;">
        SRT subtitle format with sequential numbering and speaker prefixes.
      </p>
    </div>
  </div>
</template>
