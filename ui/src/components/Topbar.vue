<script setup>
import { ref, computed, inject, onMounted, onUnmounted } from 'vue'
import { useExporter } from '../composables/useExporter'

const props = defineProps({
  transcript:        { type: Object, default: null },
  partialTranscript: { type: Object, default: null },
  metadata:          { type: Object, default: null },
  paragraphs:        { type: String, default: null },
})

const emit = defineEmits(['home'])

// ── Connectivity ───────────────────────────────────────────────────────────

const isConnected = ref(false)
const API_HOST = import.meta.env.VITE_API_HOST || 'http://localhost:8000'
let connectivityInterval = null

async function checkConnectivity() {
  try {
    const res = await fetch(`${API_HOST}/api/health`)
    if (res.ok && (await res.json()).status === 'ok') {
      isConnected.value = true
      // Stop polling once connected — assumes the backend stays up for the session;
      // revisit if live disconnects need to be detected.
      if (connectivityInterval) { clearInterval(connectivityInterval); connectivityInterval = null }
      return
    }
  } catch {
    // Network error == backend unreachable; treat the same as a non-ok health response.
  }
  isConnected.value = false
}

// ── Export setup ───────────────────────────────────────────────────────────

// Single registry replaces the old speakerDisplayMapping inject
const speakerRegistry = inject('speakerRegistry', null)

const transcriptRef = computed(() => props.transcript)
const metadataRef   = computed(() => props.metadata)
const paragraphsRef = computed(() => props.paragraphs)

const { exportContent, filename: getFilename } = useExporter({
  transcript:     transcriptRef,
  speakerRegistry,            // was: speakerDisplayMapping
  metadata:       metadataRef,
  paragraphs:     paragraphsRef,
})

// ── Format dropdown ────────────────────────────────────────────────────────

const selectedFormat = ref('TXT')
const copySuccess    = ref(false)
const formatOpen     = ref(false)

const formatOptions = [
  { id: 'TXT',  label: 'TXT'  },
  { id: 'JSON', label: 'JSON' },
  { id: 'SRT',  label: 'SRT'  },
]

function toggleFormat()    { formatOpen.value = !formatOpen.value }
function selectFormat(opt) { selectedFormat.value = opt.id; formatOpen.value = false }

function onOutsideClick(e) {
  if (!e.target.closest('.export-controls')) formatOpen.value = false
}

// ── Download / Copy ────────────────────────────────────────────────────────

function handleDownload() {
  const content = exportContent(selectedFormat.value)
  const fname   = getFilename(selectedFormat.value)
  const blob    = new Blob([content], { type: 'text/plain' })
  const url     = URL.createObjectURL(blob)
  const link    = Object.assign(document.createElement('a'), { href: url, download: fname })
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

async function handleCopy() {
  const content = exportContent(selectedFormat.value)
  try {
    await navigator.clipboard.writeText(content)
  } catch {
    const ta = Object.assign(document.createElement('textarea'), {
      value: content,
      style: 'position:fixed;opacity:0',
    })
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    document.body.removeChild(ta)
  }
  copySuccess.value = true
  setTimeout(() => { copySuccess.value = false }, 2000)
}

// ── Lifecycle ──────────────────────────────────────────────────────────────

onMounted(() => {
  checkConnectivity()
  connectivityInterval = setInterval(checkConnectivity, 3000)
  document.addEventListener('click', onOutsideClick)
})

onUnmounted(() => {
  if (connectivityInterval) clearInterval(connectivityInterval)
  document.removeEventListener('click', onOutsideClick)
})

const hasResult = computed(() => props.transcript !== null || props.partialTranscript !== null)
</script>

<template>
  <div data-testid="topbar" class="topbar">
    <span class="app-name" @click="emit('home')" data-testid="app-name">Speech to text</span>

    <div class="topbar-right">
      <Transition name="export-fade">
        <div v-if="hasResult" data-testid="export-controls" class="export-controls">

          <!-- Format Dropdown -->
          <div class="fmt-control fmt-dropdown" :class="{ open: formatOpen }" style="--i:0">
            <button class="fmt-trigger" @click.stop="toggleFormat" data-testid="format-trigger">
              <span class="fmt-trigger-value">{{ selectedFormat }}</span>
              <svg class="fmt-chevron" width="12" height="12" viewBox="0 0 12 12" fill="none">
                <path d="M3 4.5L6 7.5L9 4.5" stroke="currentColor" stroke-width="1.5"
                      stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
            </button>
            <Transition name="dropdown">
              <div v-if="formatOpen" class="fmt-menu" data-testid="format-menu">
                <button
                  v-for="opt in formatOptions" :key="opt.id"
                  class="fmt-menu-item" :class="{ selected: opt.id === selectedFormat }"
                  @click.stop="selectFormat(opt)"
                >
                  <span class="fmt-menu-item-label">{{ opt.label }}</span>
                  <svg v-if="opt.id === selectedFormat" class="fmt-check"
                       width="14" height="14" viewBox="0 0 14 14" fill="none">
                    <path d="M2.5 7L5.5 10L11.5 4" stroke="currentColor" stroke-width="1.5"
                          stroke-linecap="round" stroke-linejoin="round"/>
                  </svg>
                </button>
              </div>
            </Transition>
          </div>

          <button
            data-testid="copy-button" class="copy-button"
            :class="{ 'copy-success': copySuccess }"
            @click="handleCopy" style="--i:1"
          >
            {{ copySuccess ? 'Copied' : 'Copy' }}
          </button>

          <button
            data-testid="download-button" class="download-button"
            @click="handleDownload" style="--i:2"
          >
            Download
          </button>

          <span class="export-separator">   </span>
        </div>
      </Transition>

      <div
        data-testid="connectivity-dot" class="connectivity-dot"
        :class="{ connected: isConnected, disconnected: !isConnected }"
      />
    </div>
  </div>
</template>

<style scoped>
@keyframes fadeUp {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0);   }
}

.export-controls {
  display: flex;
  align-items: center;
  gap: var(--s2);
}
.export-controls > * {
  animation: fadeUp 200ms ease-out both;
  animation-delay: calc(var(--i, 0) * 60ms);
}

.export-fade-enter-active { transition: opacity 200ms ease-out; }
.export-fade-leave-active { transition: opacity 150ms ease-in; }
.export-fade-enter-from,
.export-fade-leave-to     { opacity: 0; }

.export-separator { color: var(--text-dim); font-size: 12px; }

.fmt-control { position: relative; }

.fmt-trigger {
  display: flex; align-items: center; gap: var(--s2);
  padding: 6px var(--s3); height: 23px;
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius-md); color: var(--text);
  font-family: var(--font-sans); font-size: 12px; cursor: pointer;
  white-space: nowrap; transition: border-color 150ms ease, background 150ms ease;
}
.fmt-trigger:hover,
.fmt-dropdown.open .fmt-trigger { border-color: #5a5950; background: #333230; }

.fmt-trigger-value { color: var(--text); font-size: 12px; font-weight: 500; }

.fmt-chevron { color: var(--text-muted); flex-shrink: 0; transition: transform 200ms ease; }
.fmt-dropdown.open .fmt-chevron { transform: rotate(180deg); }

.fmt-menu {
  position: absolute; top: calc(100% + 6px); left: 0; min-width: 100px;
  background: #2a2927; border: 1px solid var(--border); border-radius: 6px;
  box-shadow: 0 8px 24px rgba(0,0,0,.4); z-index: 100; overflow: hidden; padding: 4px;
}
.fmt-menu-item {
  display: flex; align-items: center; justify-content: space-between;
  width: 100%; padding: 8px var(--s3); background: transparent; border: none;
  border-radius: 4px; cursor: pointer; font-family: var(--font-sans);
  text-align: left; transition: background 120ms ease; gap: var(--s3);
}
.fmt-menu-item:hover { background: rgba(255,255,255,.05); }
.fmt-menu-item-label { font-size: 12px; color: var(--text); font-weight: 500; }
.fmt-check { color: var(--accent-fg); flex-shrink: 0; }

.dropdown-enter-active { transition: opacity 160ms ease, transform 160ms ease; }
.dropdown-leave-active { transition: opacity 120ms ease, transform 120ms ease; }
.dropdown-enter-from,
.dropdown-leave-to     { opacity: 0; transform: translateY(-4px); }

.topbar {
  height: 44px; background-color: var(--bg);
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 var(--s4); position: relative; z-index: 10;
}
.app-name { color: var(--text); font-size: 13px; font-weight: 500; cursor: pointer; }
.app-name:hover { opacity: .8; }

.topbar-right { display: flex; align-items: center; gap: var(--s2); }

.copy-button {
  background: transparent; border: 1px solid var(--border); color: var(--text-dim);
  padding: var(--s1) var(--s2); font-size: 12px; cursor: pointer;
  border-radius: var(--radius-md); height: 23px;
}
.copy-button:hover,
.copy-button.copy-success { border-color: var(--accent); color: var(--text); }

.download-button {
  background: var(--accent); color: var(--text-dim); border: none;
  padding: var(--s1) var(--s2); font-size: 12px; cursor: pointer;
  border-radius: var(--radius-md); height: 23px;
}
.download-button:hover { background: #4a6b4d; }

.connectivity-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--border); }
.connectivity-dot.connected { background: var(--accent-fg); animation: pulse 2s infinite; }

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50%       { opacity: .5; }
}

button:focus { outline: none; }
</style>
