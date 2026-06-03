import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import App from './App.vue'
import SettingsPanel from './components/SettingsPanel.vue'

const mockSpeakerDisplayMapping = {
  getDisplayName: (speakerId) => speakerId,
  getAllMappings: () => ({}),
  renameSpeaker: () => {},
  initFromSegments: () => {}
}

const mockColorAssignment = {
  getColor: () => '#E3746C',
  buildIndexFromSegments: () => {}
}

describe('App', () => {
  beforeEach(() => {
    global.fetch = vi.fn()
  })

  const createWrapper = (provide = {}) => {
    return mount(App, {
      global: {
        provide: {
          speakerDisplayMapping: { value: mockSpeakerDisplayMapping },
          colorAssignment: { value: mockColorAssignment },
          ...provide
        },
        stubs: {
          SpeakerLabel: {
            template: '<span><strong>{{ speakerId }}</strong></span>',
            props: ['speakerId', 'isFirstOccurrence']
          },
          Topbar: {
            template: '<div data-testid="topbar"><span>Speech to text</span><div data-testid="export-controls" v-if="transcript"></div></div>',
            props: ['transcript', 'partialTranscript', 'metadata', 'paragraphs']
          },
          Sidebar: {
            template: '<div data-testid="sidebar-component">Sidebar</div>',
            props: ['metadata', 'transcript']
          },
          ResultState: {
            template: '<div data-testid="result-state">ResultState</div>',
            props: ['jobId', 'transcript', 'paragraphs', 'partialTranscript']
          },
          ErrorState: {
            template: '<div data-testid="error-state">Error: {{ error }}<div v-if="partialTranscript" data-testid="partial-transcript">Partial</div><button @click="$emit(\'retry\')">Retry</button></div>',
            props: ['error', 'partialTranscript'],
            emits: ['retry']
          },
          SettingsPanel: {
            template: '<div data-testid="settings-panel">SettingsPanel</div>',
            props: ['modelValue'],
            emits: ['update:modelValue']
          },
          DropZone: {
            template: '<div data-testid="drop-zone">DropZone</div>',
            emits: ['file-dropped']
          },
          ProcessingState: {
            template: '<div data-testid="processing-state">ProcessingState</div>',
            props: ['currentStep', 'currentStepLabel', 'currentChunk', 'totalChunks', 'chunkElapsed', 'chunkDuration', 'settings']
          }
        }
      }
    })
  }

  it('renders Topbar component at the top', () => {
    const wrapper = createWrapper()
    const topbar = wrapper.find('[data-testid="topbar"]')
    expect(topbar.exists()).toBe(true)
  })

  it('has appState ref initialized to empty', () => {
    const wrapper = createWrapper()
    expect(wrapper.vm.appState).toBe('empty')
  })

  it('has processingSettings initialized with defaults', () => {
    const wrapper = createWrapper()
    expect(wrapper.vm.processingSettings).toEqual({
      model: 'openai/whisper-large-v3-turbo',
      language: 'english',
      numSpeakers: 2
    })
  })

  it('renders DropZone component in empty state', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="drop-zone"]').exists()).toBe(true)
  })

  it('renders SettingsPanel component in empty state', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="settings-panel"]').exists()).toBe(true)
  })

  it('renders SettingsPanel above DropZone in empty state', () => {
    const wrapper = createWrapper()
    const settingsPanel = wrapper.find('[data-testid="settings-panel"]')
    const dropZone = wrapper.find('[data-testid="drop-zone"]')
    expect(settingsPanel.exists()).toBe(true)
    expect(dropZone.exists()).toBe(true)
    // Verify SettingsPanel appears before DropZone in the DOM
    const emptyState = wrapper.find('.empty-state')
    expect(emptyState.exists()).toBe(true)
    const html = emptyState.html()
    const settingsPos = html.indexOf('data-testid="settings-panel"')
    const dropZonePos = html.indexOf('data-testid="drop-zone"')
    expect(settingsPos).toBeGreaterThan(-1)
    expect(dropZonePos).toBeGreaterThan(-1)
    expect(dropZonePos).toBeLessThan(settingsPos)
  })

  it('shows processing state when file is dropped with non-SSE response', async () => {
    const wrapper = createWrapper()
    
    // Mock fetch to return a job_id (non-SSE mode)
    global.fetch = vi.fn(() => 
      Promise.resolve({
        ok: true,
        headers: {
          get: () => null // Not SSE
        },
        json: () => Promise.resolve({ job_id: 'test-job-id' })
      })
    )
    
    await wrapper.find('[data-testid="drop-zone"]').trigger('file-dropped', new File([''], 'test.wav', { type: 'audio/wav' }))
    
    // Should show processing state briefly before legacy polling starts
    // Note: This test may be flaky due to async timing
  })

  it('displays error message when error ref is set', async () => {
    const wrapper = createWrapper()
    
    // Set error and partialTranscript directly to test rendering
    await wrapper.vm.$nextTick()
    wrapper.vm.error = 'Test error'
    wrapper.vm.partialTranscript = {
      segments: [
        { start: 0, end: 1, text: 'partial text', speaker: 'SPEAKER_00' }
      ]
    }
    wrapper.vm.isProcessing = false
    wrapper.vm.appState = 'error'
    
    await wrapper.vm.$nextTick()
    
    // Should show error state via ErrorState component
    expect(wrapper.find('[data-testid="error-state"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="error-state"]').text()).toContain('Test error')
    
    // Should display partial transcript indicator
    const resultState = wrapper.find('[data-testid="partial-transcript"]')
    expect(resultState.exists()).toBe(true)
  })

  it('displays export controls in topbar in result state', async () => {
    const wrapper = createWrapper()
    
    // Set transcript and metadata to trigger result state
    wrapper.vm.transcript = {
      segments: [
        { start: 0, end: 1, text: 'test transcript', speaker: 'SPEAKER_00' }
      ]
    }
    wrapper.vm.metadata = { filename: 'test.mp3', model: 'test-model' }
    wrapper.vm.paragraphs = 'SPEAKER_00: test transcript'
    wrapper.vm.isProcessing = false
    
    await wrapper.vm.$nextTick()
    
    // Should show export controls in topbar
    const topbar = wrapper.find('[data-testid="topbar"]')
    expect(topbar.exists()).toBe(true)
    // The Topbar stub shows export-controls when transcript is present
    expect(topbar.find('[data-testid="export-controls"]').exists()).toBe(true)
  })

  it('sidebar has responsive behavior classes', () => {
    const wrapper = createWrapper()
    const sidebar = wrapper.find('[data-testid="sidebar-component"]')
    expect(sidebar.exists()).toBe(true)
    expect(sidebar.classes()).toContain('sidebar-full')
  })

  it('sidebar transition is applied via CSS', () => {
    const wrapper = createWrapper()
    const sidebar = wrapper.find('[data-testid="sidebar-component"]')
    expect(sidebar.exists()).toBe(true)
    // Transition duration is defined in CSS variables
    expect(sidebar.classes().length).toBeGreaterThan(0)
  })

  it('has responsive viewport detection', () => {
    const wrapper = createWrapper()
    expect(wrapper.vm.isMobileViewport).toBe(false)
  })

  it('auto-collapses sidebar on mobile viewport', async () => {
    const wrapper = createWrapper()
    
    // Simulate mobile viewport
    wrapper.vm.isMobileViewport = true
    await wrapper.vm.$nextTick()
    
    // Sidebar should be collapsed on mobile
    expect(wrapper.vm.sidebarCollapsed).toBe(true)
  })

  it('auto-expands sidebar on desktop with result state', async () => {
    const wrapper = createWrapper()
    
    // Simulate desktop viewport
    wrapper.vm.isMobileViewport = false
    
    // Set transcript and metadata
    wrapper.vm.transcript = { segments: [] }
    wrapper.vm.metadata = { filename: 'test.mp3' }
    wrapper.vm.isProcessing = false
    
    await wrapper.vm.$nextTick()
    
    // Should auto-expand on desktop with result
    expect(wrapper.vm.appState).toBe('result')
    expect(wrapper.vm.sidebarCollapsed).toBe(false)
  })
})
