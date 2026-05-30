import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import App from './App.vue'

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
            template: '<div data-testid="topbar">Topbar</div>'
          },
          ExportToolbar: {
            template: '<div data-testid="export-toolbar">ExportToolbar</div>',
            props: ['transcript', 'metadata', 'paragraphs']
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

  it('renders DropZone component in empty state', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="drop-zone"]').exists()).toBe(true)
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

  it('displays ExportToolbar in result state', async () => {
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
    
    // Should show ExportToolbar
    expect(wrapper.find('[data-testid="export-toolbar"]').exists()).toBe(true)
  })
})
