import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import { ref } from 'vue'
import ResultState from './ResultState.vue'

class MockSpeakerDisplayMapping {
  constructor() {
    this.mappings = {}
  }

  getDisplayName(speakerId) {
    return this.mappings[speakerId] || speakerId
  }

  renameSpeaker(speakerId, newName) {
    if (newName && newName.trim()) {
      this.mappings[speakerId] = newName
    } else {
      delete this.mappings[speakerId]
    }
  }
}

class MockColorAssignment {
  constructor() {
    this.colors = new Map()
  }

  getColor(speakerId) {
    if (!this.colors.has(speakerId)) {
      this.colors.set(speakerId, '#E3746C')
    }
    return this.colors.get(speakerId)
  }

  buildIndexFromSegments(segments) {
    for (const seg of segments) {
      if (!this.colors.has(seg.speaker)) {
        this.colors.set(seg.speaker, '#E3746C')
      }
    }
  }
}

const mockTranscript = {
  segments: [
    { start: 0.0, end: 2.5, text: "Hello, how are you today?", speaker: "SPEAKER_00" },
    { start: 2.5, end: 4.0, text: "I'm doing well, thank you.", speaker: "SPEAKER_01" },
    { start: 4.0, end: 6.5, text: "That's great to hear!", speaker: "SPEAKER_00" }
  ]
}

const mockColorAssignment = new MockColorAssignment()
mockColorAssignment.buildIndexFromSegments(mockTranscript.segments)

const mockSpeakerDisplayMapping = ref(new MockSpeakerDisplayMapping())

describe('ResultState', () => {
  const createWrapper = (props = {}, provide = {}) => {
    return mount(ResultState, {
      props,
      global: {
        provide: {
          speakerDisplayMapping: mockSpeakerDisplayMapping,
          colorAssignment: ref(mockColorAssignment),
          ...provide
        },
        stubs: {
          SpeakerLabel: {
            template: '<span data-testid="speaker-label">{{ speakerId }}</span>',
            props: ['speakerId', 'isFirstOccurrence']
          }
        }
      }
    })
  }

  it('renders without transcript', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="result-state"]').exists()).toBe(true)
  })

  it('displays transcript segments when provided', () => {
    const wrapper = createWrapper({ transcript: mockTranscript })
    
    expect(wrapper.find('[data-testid="result-state"]').exists()).toBe(true)
    const paragraphs = wrapper.findAll('[data-testid="paragraph"]')
    expect(paragraphs).toHaveLength(mockTranscript.segments.length)
  })

  it('displays timestamp in font-mono with accent-fg color', () => {
    const wrapper = createWrapper({ transcript: mockTranscript })
    const timestamps = wrapper.findAll('[data-testid="timestamp"]')
    expect(timestamps).toHaveLength(mockTranscript.segments.length)
    const firstTimestamp = timestamps[0]
    expect(firstTimestamp.classes()).toContain('timestamp')
    expect(firstTimestamp.text()).toBe('00:00:00')
  })

  it('displays speaker name with correct styling', () => {
    const wrapper = createWrapper({ transcript: mockTranscript })
    const speakerLabels = wrapper.findAll('[data-testid="speaker-label"]')
    expect(speakerLabels).toHaveLength(mockTranscript.segments.length)
  })

  it('displays paragraph text with correct styling', () => {
    const wrapper = createWrapper({ transcript: mockTranscript })
    const texts = wrapper.findAll('[data-testid="paragraph-text"]')
    expect(texts).toHaveLength(mockTranscript.segments.length)
    const firstText = texts[0]
    expect(firstText.classes()).toContain('paragraph-text')
    expect(firstText.text()).toContain('Hello, how are you today?')
  })

  it('displays row separator between paragraphs', () => {
    const wrapper = createWrapper({ transcript: mockTranscript })
    const separators = wrapper.findAll('[data-testid="row-separator"]')
    // Should have separator after each paragraph except the last one
    expect(separators).toHaveLength(mockTranscript.segments.length - 1)
  })

  it('displays timestamps in HH:MM:SS format', () => {
    const wrapper = createWrapper({ transcript: mockTranscript })
    const timestamps = wrapper.findAll('[data-testid="timestamp"]')
    expect(timestamps[0].text()).toBe('00:00:00')
    expect(timestamps[1].text()).toBe('00:00:02')
    expect(timestamps[2].text()).toBe('00:00:04')
  })

  it('displays partial transcript when provided', () => {
    const partialTranscript = {
      segments: [
        { start: 0.0, end: 1.0, text: "Partial", speaker: "SPEAKER_00" }
      ]
    }
    const wrapper = createWrapper({ partialTranscript })
    expect(wrapper.find('[data-testid="result-state"]').exists()).toBe(true)
  })

  it('displays paragraphs when provided', () => {
    const paragraphs = "[0.00] SPEAKER_00: Hello\n[2.50] SPEAKER_01: World"
    const wrapper = createWrapper({ paragraphs })
    const paragraphElements = wrapper.findAll('[data-testid="paragraph"]')
    expect(paragraphElements).toHaveLength(2)
  })
})
