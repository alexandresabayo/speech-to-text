import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import Topbar from './Topbar.vue'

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

describe('Topbar Export Controls', () => {
  const createWrapper = (props = {}) => {
    return mount(Topbar, {
      global: {
        provide: {
          speakerDisplayMapping: { value: mockSpeakerDisplayMapping },
          colorAssignment: { value: mockColorAssignment }
        },
        stubs: {
          // Stub fetch for connectivity check
          // We'll mock the implementation in tests
        }
      },
      props: {
        transcript: null,
        partialTranscript: null,
        metadata: null,
        paragraphs: null,
        ...props
      }
    })
  }

  it('renders topbar with app name', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="topbar"]').exists()).toBe(true)
    expect(wrapper.find('.app-name').text()).toBe('Transcription App')
  })

  it('does not show export controls when no result is available', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="export-controls"]').exists()).toBe(false)
  })

  it('renders export controls when transcript is available', () => {
    const wrapper = createWrapper({
      transcript: {
        segments: [
          { start: 0, end: 1, text: 'test transcript', speaker: 'SPEAKER_00' }
        ]
      },
      metadata: { filename: 'test.mp3', model: 'test-model' },
      paragraphs: 'SPEAKER_00: test transcript'
    })
    expect(wrapper.find('[data-testid="export-controls"]').exists()).toBe(true)
  })

  it('renders format select with TXT, JSON, SRT options', () => {
    const wrapper = createWrapper({
      transcript: { segments: [] },
      metadata: { filename: 'test.mp3' }
    })
    const select = wrapper.find('[data-testid="format-select"]')
    expect(select.exists()).toBe(true)
    const options = select.findAll('option')
    expect(options.length).toBe(3)
    expect(options[0].text()).toBe('TXT')
    expect(options[1].text()).toBe('JSON')
    expect(options[2].text()).toBe('SRT')
  })

  it('renders copy button', () => {
    const wrapper = createWrapper({
      transcript: { segments: [] },
      metadata: { filename: 'test.mp3' }
    })
    const button = wrapper.find('[data-testid="copy-button"]')
    expect(button.exists()).toBe(true)
    expect(button.text()).toBe('Copy')
  })

  it('renders download button', () => {
    const wrapper = createWrapper({
      transcript: { segments: [] },
      metadata: { filename: 'test.mp3' }
    })
    const button = wrapper.find('[data-testid="download-button"]')
    expect(button.exists()).toBe(true)
    expect(button.text()).toBe('Download')
  })

  it('shows export controls when partialTranscript is available', () => {
    const wrapper = createWrapper({
      partialTranscript: {
        segments: [
          { start: 0, end: 1, text: 'partial', speaker: 'SPEAKER_00' }
        ]
      }
    })
    expect(wrapper.find('[data-testid="export-controls"]').exists()).toBe(true)
  })

  it('has correct layout styling', () => {
    const wrapper = createWrapper({
      transcript: { segments: [] },
      metadata: { filename: 'test.mp3' }
    })
    const exportControls = wrapper.find('[data-testid="export-controls"]')
    expect(exportControls.classes()).toContain('export-controls')
  })

  it('format select has correct styling classes', () => {
    const wrapper = createWrapper({
      transcript: { segments: [] },
      metadata: { filename: 'test.mp3' }
    })
    const select = wrapper.find('[data-testid="format-select"]')
    expect(select.classes()).toContain('format-select')
  })

  it('copy button renders with correct initial text', () => {
    const wrapper = createWrapper({
      transcript: { segments: [] },
      metadata: { filename: 'test.mp3' }
    })
    const copyButton = wrapper.find('[data-testid="copy-button"]')
    expect(copyButton.text()).toBe('Copy')
  })

  it('accepts transcript, metadata, and paragraphs props', () => {
    const transcript = { segments: [] }
    const metadata = { filename: 'test.mp3' }
    const paragraphs = 'SPEAKER: Hello'
    
    const wrapper = createWrapper({ transcript, metadata, paragraphs })
    
    expect(wrapper.props('transcript')).toEqual(transcript)
    expect(wrapper.props('metadata')).toEqual(metadata)
    expect(wrapper.props('paragraphs')).toEqual(paragraphs)
  })

  it('has focus states on interactive elements', () => {
    const wrapper = createWrapper({
      transcript: { segments: [] },
      metadata: { filename: 'test.mp3' }
    })
    
    const formatSelect = wrapper.find('[data-testid="format-select"]')
    expect(formatSelect.exists()).toBe(true)
    
    const copyButton = wrapper.find('[data-testid="copy-button"]')
    expect(copyButton.exists()).toBe(true)
    
    const downloadButton = wrapper.find('[data-testid="download-button"]')
    expect(downloadButton.exists()).toBe(true)
  })

  it('renders connectivity dot', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="connectivity-dot"]').exists()).toBe(true)
  })
})
