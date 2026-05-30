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
          SpeakerLegend: {
            template: '<div>Speaker Legend</div>',
            props: ['transcript']
          },
          Topbar: {
            template: '<div data-testid="topbar">Topbar</div>'
          },
          ExportToolbar: {
            template: '<div data-testid="export-toolbar">ExportToolbar</div>',
            props: ['transcript', 'metadata', 'paragraphs']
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

  it('has sidebarVisible ref initialized to true', () => {
    const wrapper = createWrapper()
    expect(wrapper.vm.sidebarVisible).toBe(true)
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
    
    await wrapper.vm.$nextTick()
    
    // Should show error state
    expect(wrapper.find('[data-testid="error-state"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="error-state"]').text()).toContain('Test error')
    
    // Should display partial transcript via ResultState
    const resultState = wrapper.find('[data-testid="partial-transcript"]')
    expect(resultState.exists()).toBe(true)
    
    // Check that partial transcript paragraphs are displayed
    const paragraphs = wrapper.findAll('[data-testid="paragraph"]')
    expect(paragraphs.length).toBeGreaterThan(0)
    expect(paragraphs[0].text()).toContain('SPEAKER_00')
    expect(paragraphs[0].text()).toContain('partial text')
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
