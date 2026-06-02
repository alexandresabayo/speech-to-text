<script setup>
import { ref, computed, onMounted, onUnmounted, inject } from 'vue'

const props = defineProps({
  transcript: {
    type: Object,
    default: null
  },
  partialTranscript: {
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

const isConnected = ref(false)

const API_HOST = import.meta.env.VITE_API_HOST || 'http://localhost:8000'

let connectivityInterval = null

async function checkConnectivity() {
  try {
    const response = await fetch(`${API_HOST}/api/health`)
    if (response.ok) {
      const data = await response.json()
      if (data.status === 'ok') {
        isConnected.value = true
        if (connectivityInterval) {
          clearInterval(connectivityInterval)
          connectivityInterval = null
        }
        return
      }
    }
  } catch {
    // fetch failed
  }
  isConnected.value = false
}

const speakerDisplayMapping = inject('speakerDisplayMapping', null)

const selectedFormat = ref('TXT')
const copySuccess = ref(false)
const formatOpen = ref(false)

const formatOptions = [
  { id: 'TXT', label: 'TXT' },
  { id: 'JSON', label: 'JSON' },
  { id: 'SRT', label: 'SRT' },
]

function toggleFormat() {
  formatOpen.value = !formatOpen.value
}

function selectFormat(opt) {
  selectedFormat.value = opt.id
  formatOpen.value = false
}

function onOutsideClick(e) {
  if (!e.target.closest('.export-controls')) {
    formatOpen.value = false
  }
}

onMounted(() => {
  checkConnectivity()
  connectivityInterval = setInterval(checkConnectivity, 3000)
  document.addEventListener('click', onOutsideClick)
})

onUnmounted(() => {
  if (connectivityInterval) {
    clearInterval(connectivityInterval)
  }
  document.removeEventListener('click', onOutsideClick)
})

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
    setTimeout(() => { copySuccess.value = false }, 2000)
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
    setTimeout(() => { copySuccess.value = false }, 2000)
  }
}

function handleCopy() {
  copyToClipboard()
}

function handleDownload() {
  downloadExport()
}

const hasResult = computed(() => props.transcript !== null || props.partialTranscript !== null)

const emit = defineEmits(['home'])

function handleAppNameClick() {
  emit('home')
}
</script>

<template>
  <div data-testid="topbar" class="topbar">
    <span class="app-name" @click="handleAppNameClick" data-testid="app-name">Speech to Text</span>
    <div class="topbar-right">
      <Transition name="export-fade">
        <div
          v-if="hasResult"
          data-testid="export-controls"
          class="export-controls"
        >
          <!-- Format Dropdown -->
          <div class="fmt-control fmt-dropdown" :class="{ open: formatOpen }" style="--i:0">
            <button class="fmt-trigger" @click.stop="toggleFormat" data-testid="format-trigger">
              <span class="fmt-trigger-value">{{ selectedFormat }}</span>
              <svg class="fmt-chevron" width="12" height="12" viewBox="0 0 12 12" fill="none">
                <path d="M3 4.5L6 7.5L9 4.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
            </button>
            <Transition name="dropdown">
              <div v-if="formatOpen" class="fmt-menu" data-testid="format-menu">
                <button
                  v-for="opt in formatOptions"
                  :key="opt.id"
                  class="fmt-menu-item"
                  :class="{ selected: opt.id === selectedFormat }"
                  @click.stop="selectFormat(opt)"
                >
                  <span class="fmt-menu-item-label">{{ opt.label }}</span>
                  <svg v-if="opt.id === selectedFormat" class="fmt-check" width="14" height="14" viewBox="0 0 14 14" fill="none">
                    <path d="M2.5 7L5.5 10L11.5 4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
                  </svg>
                </button>
              </div>
            </Transition>
          </div>
          <button
            data-testid="copy-button"
            class="copy-button"
            :class="{ 'copy-success': copySuccess }"
            @click="handleCopy"
            style="--i:1"
          >
            <span>{{ copySuccess ? 'Copied' : 'Copy' }}</span>
          </button>
          <button
            data-testid="download-button"
            class="download-button"
            @click="handleDownload"
            style="--i:2"
          >
            Download
          </button>
          <span class="export-separator">   </span>
        </div>
      </Transition>
      <div
        data-testid="connectivity-dot"
        class="connectivity-dot"
        :class="{ connected: isConnected, disconnected: !isConnected }"
      ></div>
    </div>
  </div>
</template>

<style scoped>
/* ── Entrance animation ──────────────────────────────────── */
@keyframes fadeUp {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0);   }
}

/* ── Export controls entrance ──────────────────────────────── */
.export-controls {
  display: flex;
  align-items: center;
  gap: var(--s2);
}

.export-controls > * {
  animation: fadeUp 200ms ease-out both;
  animation-delay: calc(var(--i, 0) * 60ms);
}

.export-fade-enter-active {
  transition: opacity 200ms ease-out;
}
.export-fade-leave-active {
  transition: opacity 150ms ease-in;
}
.export-fade-enter-from,
.export-fade-leave-to {
  opacity: 0;
}

.export-separator {
  color: var(--text-dim);
  font-size: 12px;
}

/* ── Format dropdown (custom) ──────────────────────────────── */
.fmt-control {
  position: relative;
}

.fmt-trigger {
  display: flex;
  align-items: center;
  gap: var(--s2);
  padding: 6px var(--s3);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  color: var(--text);
  font-family: var(--font-sans);
  font-size: 12px;
  cursor: pointer;
  white-space: nowrap;
  transition: border-color 150ms ease, background 150ms ease;
  height: 23px;
}

.fmt-trigger:hover {
  border-color: #5a5950;
  background: #333230;
}

.fmt-dropdown.open .fmt-trigger {
  border-color: #5a5950;
  background: #333230;
}

.fmt-trigger-value {
  color: var(--text);
  font-size: 12px;
  font-weight: 500;
}

.fmt-chevron {
  color: var(--text-muted);
  flex-shrink: 0;
  transition: transform 200ms ease;
}

.fmt-dropdown.open .fmt-chevron {
  transform: rotate(180deg);
}

.fmt-menu {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  min-width: 100px;
  background: #2a2927;
  border: 1px solid var(--border);
  border-radius: 6px;
  box-shadow: 0 8px 24px rgba(0,0,0,0.4);
  z-index: 100;
  overflow: hidden;
  padding: 4px;
}

.fmt-menu-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 8px var(--s3);
  background: transparent;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-family: var(--font-sans);
  text-align: left;
  transition: background 120ms ease;
  gap: var(--s3);
}

.fmt-menu-item:hover:not(.disabled) {
  background: rgba(255,255,255,0.05);
}

.fmt-menu-item.selected {
  background: transparent;
}

.fmt-menu-item-label {
  font-size: 12px;
  color: var(--text);
  font-weight: 500;
}

.fmt-check {
  color: var(--accent-fg);
  flex-shrink: 0;
}

/* ── Dropdown transition ──────────────────────────────────── */
.dropdown-enter-active {
  transition: opacity 160ms ease, transform 160ms ease;
}
.dropdown-leave-active {
  transition: opacity 120ms ease, transform 120ms ease;
}
.dropdown-enter-from,
.dropdown-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

/* ── Topbar base ──────────────────────────────────────────── */
.topbar {
  height: 44px;
  background-color: var(--bg);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 var(--s4);
}

.app-name {
  color: var(--text);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
}

.app-name:hover {
  opacity: 0.8;
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: var(--s2);
}

.copy-button {
  background: transparent;
  border: 1px solid var(--border);
  color: var(--text-dim);
  padding: var(--s1) var(--s2);
  font-size: 12px;
  cursor: pointer;
  border-radius: var(--radius-md);
  height: 23px;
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
  outline: none;
}

.download-button {
  background: var(--accent);
  color: var(--accent-fg);
  border: none;
  padding: var(--s1) var(--s2);
  font-size: 12px;
  cursor: pointer;
  border-radius: var(--radius-md);
  height: 23px;
}

.download-button:hover {
  background: #4a6b4d;
}

.download-button:focus {
  outline: none;
}

.connectivity-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background-color: var(--border);
}

.connectivity-dot.connected {
  background-color: var(--accent-fg);
  animation: pulse 2s infinite;
}

.connectivity-dot.disconnected {
  background-color: var(--border);
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.topbar:focus {
  outline: none;
}
</style>