import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import { ref } from 'vue'
import ResultState from './ResultState.vue'

/**
 * Minimal SpeakerRegistry stand-in, provided under the 'speakerRegistry'
 * key that ResultState.vue (and its child SpeakerLabel, stubbed below)
 * actually inject. Previously this file built two separate mock classes
 * (MockSpeakerDisplayMapping / MockColorAssignment) and provided them under
 * the retired 'speakerDisplayMapping' / 'colorAssignment' keys — those
 * classes were merged into SpeakerRegistry, and nothing in this tree
 * injects the old keys anymore. None of the tests below actually exercised
 * those mocks (SpeakerLabel is stubbed to render speakerId directly), so
 * the mismatch was harmless, but it was misleading scaffolding that didn't
 * match the real injection contract.
 */
class MockSpeakerRegistry {
  constructor() {
    this.names = {}
    this.colors = {}
  }

  getDisplayName(speakerId) {
    return this.names[speakerId] ?? speakerId
  }

  getColor(speakerId) {
    return this.colors[speakerId] ?? '#E3746C'
  }

  rename(speakerId, newName) {
    if (newName && newName.trim()) {
      this.names[speakerId] = newName
    } else {
      delete this.names[speakerId]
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

const mockSpeakerRegistry = ref(new MockSpeakerRegistry())

describe('ResultState', () => {
  const createWrapper = (props = {}, provide = {}) => {
    return mount(ResultState, {
      props,
      global: {
        provide: {
          speakerRegistry: mockSpeakerRegistry,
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
