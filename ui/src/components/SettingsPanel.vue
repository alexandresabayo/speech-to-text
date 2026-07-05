<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'

const props = defineProps({
  modelValue: {
    type: Object,
    default: () => ({
      model: 'openai/whisper-large-v3-turbo',
      language: 'english',
      numSpeakers: 2
    })
  }
})

const emit = defineEmits(['update:modelValue'])

const settings = ref({ ...props.modelValue })

const languageOptions = [
  { id: 'english', label: 'English', available: true },
  { id: 'french', label: 'French', available: true },
  { id: 'arabic', label: 'Arabic', available: true },
]

const modelOptions = computed(() => [
  { id: 'openai/whisper-large-v3-turbo', label: 'Whisper Large V3 Turbo', sub: '~8x faster · slight quality tradeoff', available: settings.value.language !== 'arabic' },
  { id: 'openai/whisper-large-v3', label: 'Whisper Large V3', sub: 'Max accuracy · best for noisy audio', available: true },
])

const speakerOptions = [1, 2, 3, 4]

const modelOpen    = ref(false)
const languageOpen = ref(false)

function toggleModel() {
  modelOpen.value    = !modelOpen.value
  languageOpen.value = false
}

function toggleLanguage() {
  languageOpen.value = !languageOpen.value
  modelOpen.value    = false
}

function selectModel(opt) {
  if (!opt.available) return
  settings.value = { ...settings.value, model: opt.id }
  modelOpen.value = false
  emit('update:modelValue', { ...settings.value })
}

function selectLanguage(opt) {
  if (!opt.available) return
  // Force whisper-large-v3 for Arabic because turbo's quality tradeoff 
  // disproportionately hurts Arabic transcription accuracy, especially dialectal Arabic
  const newSettings = { ...settings.value, language: opt.id }
  if (opt.id === 'arabic') {
    newSettings.model = 'openai/whisper-large-v3'
  }
  settings.value = newSettings
  languageOpen.value = false
  emit('update:modelValue', { ...settings.value })
}

function selectSpeakers(n) {
  settings.value = { ...settings.value, numSpeakers: n }
  emit('update:modelValue', { ...settings.value })
}

const modelLabel = computed(() =>
  modelOptions.value.find(m => m.id === settings.value.model)?.label ?? settings.value.model
)

const languageLabel = computed(() =>
  languageOptions.find(l => l.id === settings.value.language)?.label ?? settings.value.language
)

function onOutsideClick(e) {
  if (!e.target.closest('.sp-control')) {
    modelOpen.value    = false
    languageOpen.value = false
  }
}

onMounted(()  => document.addEventListener('click', onOutsideClick))
onUnmounted(() => document.removeEventListener('click', onOutsideClick))
</script>

<template>
  <div class="settings-panel" data-testid="settings-panel">

    <!-- ── Model ──────────────────────────────────────────── -->
    <div class="sp-control sp-dropdown" :class="{ open: modelOpen }" style="--i:0">
      <button class="sp-trigger" @click.stop="toggleModel" data-testid="model-trigger">
        <span class="sp-trigger-label">model</span>
        <span class="sp-trigger-value">{{ modelLabel }}</span>
        <svg class="sp-chevron" width="12" height="12" viewBox="0 0 12 12" fill="none">
          <path d="M3 4.5L6 7.5L9 4.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
      </button>

      <Transition name="dropdown">
        <div v-if="modelOpen" class="sp-menu" data-testid="model-menu">
          <button
            v-for="opt in modelOptions"
            :key="opt.id"
            class="sp-menu-item"
            :class="{ selected: opt.id === settings.model, disabled: !opt.available }"
            @click.stop="selectModel(opt)"
          >
            <span class="sp-menu-item-text">
              <span class="sp-menu-item-label">{{ opt.label }}</span>
              <span v-if="opt.sub" class="sp-menu-item-sub">{{ opt.sub }}</span>
            </span>
            <svg v-if="opt.id === settings.model" class="sp-check" width="14" height="14" viewBox="0 0 14 14" fill="none">
              <path d="M2.5 7L5.5 10L11.5 4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </button>
        </div>
      </Transition>
    </div>

    <!-- ── Language ───────────────────────────────────────── -->
    <div class="sp-control sp-dropdown" :class="{ open: languageOpen }" style="--i:1">
      <button class="sp-trigger" @click.stop="toggleLanguage" data-testid="language-trigger">
        <span class="sp-trigger-label">language</span>
        <span class="sp-trigger-value">{{ languageLabel }}</span>
        <svg class="sp-chevron" width="12" height="12" viewBox="0 0 12 12" fill="none">
          <path d="M3 4.5L6 7.5L9 4.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
      </button>

      <Transition name="dropdown">
        <div v-if="languageOpen" class="sp-menu" data-testid="language-menu">
          <button
            v-for="opt in languageOptions"
            :key="opt.id"
            class="sp-menu-item"
            :class="{ selected: opt.id === settings.language, disabled: !opt.available }"
            @click.stop="selectLanguage(opt)"
          >
            <span class="sp-menu-item-text">
              <span class="sp-menu-item-label">{{ opt.label }}</span>
              <span v-if="opt.hint" class="sp-menu-item-hint">{{ opt.hint }}</span>
            </span>
            <svg v-if="opt.id === settings.language" class="sp-check" width="14" height="14" viewBox="0 0 14 14" fill="none">
              <path d="M2.5 7L5.5 10L11.5 4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </button>
        </div>
      </Transition>
    </div>

    <!-- ── Speakers ───────────────────────────────────────── -->
    <div class="sp-control sp-speakers" style="--i:2" data-testid="speakers-control">
      <span class="sp-trigger-label">speakers</span>
      <div class="sp-seg">
        <button
          v-for="n in speakerOptions"
          :key="n"
          class="sp-seg-btn"
          :class="{ active: settings.numSpeakers === n }"
          @click="selectSpeakers(n)"
          :data-testid="`speakers-${n}`"
        >{{ n }}</button>
      </div>
    </div>

  </div>
</template>

<style scoped>
/* ── Entrance animation ──────────────────────────────────── */
@keyframes fadeUp {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0);   }
}

.sp-control {
  animation: fadeUp 350ms ease-out both;
  animation-delay: calc(var(--i, 0) * 70ms);
}

/* ── Panel layout ─────────────────────────────────────────── */
.settings-panel {
  display: flex;
  gap: var(--s2);
  flex-wrap: wrap;
  justify-content: center;
  align-items: center;
}

/* ── Shared control base ─────────────────────────────────── */
.sp-control {
  position: relative;
}

/* ── Trigger button (shared by model + language) ─────────── */
.sp-trigger {
  display: flex;
  align-items: center;
  gap: var(--s2);
  padding: 6px var(--s3);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  color: var(--text-dim);
  font-family: var(--font-sans);
  font-size: 12px;
  cursor: pointer;
  white-space: nowrap;
  transition: border-color 150ms ease, background 150ms ease;
  height: 28px;
}

.sp-trigger:hover {
  border-color: #5a5950;
  background: #333230;
}

.sp-dropdown.open .sp-trigger {
  border-color: #5a5950;
  background: #333230;
}

.sp-trigger-label {
  color: var(--text-muted);
  font-size: 10px;
  letter-spacing: 0.05em;
  text-transform: capitalize;
}

.sp-trigger-value {
  color: var(--text);
  font-size: 12px;
}

.sp-chevron {
  color: var(--text-muted);
  flex-shrink: 0;
  transition: transform 200ms ease;
}

.sp-dropdown.open .sp-chevron {
  transform: rotate(180deg);
}

/* ── Dropdown menu ───────────────────────────────────────── */
.sp-menu {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  min-width: 138px;
  background: #2a2927;
  border: 1px solid var(--border);
  border-radius: 6px;
  box-shadow: 0 8px 24px rgba(0,0,0,0.4);
  z-index: 100;
  overflow: hidden;
  padding: 4px;
}

.sp-menu-item {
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

.sp-menu-item:hover:not(.disabled) {
  background: rgba(255,255,255,0.05);
}

.sp-menu-item.disabled {
  cursor: default;
  opacity: 0.4;
}

.sp-menu-item-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.sp-menu-item-label {
  font-size: 13px;
  color: var(--text);
}

.sp-menu-item-sub {
  font-size: 10px;
  color: var(--text-muted);
  letter-spacing: 0.02em;
  white-space: nowrap;
}

.sp-menu-item-hint {
  font-size: 10px;
  color: var(--text-muted);
  font-style: italic;
}

.sp-check {
  color: var(--accent-fg);
  flex-shrink: 0;
}

/* ── Dropdown transition ─────────────────────────────────── */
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

/* ── Speakers segmented control ──────────────────────────── */
.sp-speakers {
  display: flex;
  align-items: center;
  gap: var(--s2);
  padding: 6px var(--s3);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  height: 28px;
}

.sp-seg {
  display: flex;
  gap: 2px;
}

.sp-seg-btn {
  width: 22px;
  height: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: 3px;
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--text-muted);
  cursor: pointer;
  transition: background 120ms ease, color 120ms ease;
}

.sp-seg-btn:hover {
  background: rgba(255,255,255,0.06);
  color: var(--text-dim);
}

.sp-seg-btn.active {
  background: var(--accent);
  color: var(--text-dim);
  font-size: 11px;
}
</style>
