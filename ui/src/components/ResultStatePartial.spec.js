import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import { ref } from 'vue'
import ResultState from './ResultState.vue'

/**
 * See ResultState.spec.js for why this is a single MockSpeakerRegistry
 * provided under 'speakerRegistry' rather than two mocks under the retired
 * 'speakerDisplayMapping' / 'colorAssignment' keys.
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

const mockPartialTranscript = {
  segments: [
    { start: 0.0, end: 2.5, text: "Hello, how are you today?", speaker: "SPEAKER_00" },
    { start: 2.5, end: 4.0, text: "I'm doing well, thank you.", speaker: "SPEAKER_01" }
  ]
}

const mockSpeakerRegistry = ref(new MockSpeakerRegistry())

describe('ResultState with partial transcript', () => {
  const createWrapper = (props = {}) => {
    return mount(ResultState, {
      props,
      global: {
        provide: {
          speakerRegistry: mockSpeakerRegistry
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

  it('renders partial transcript paragraphs when provided', () => {
    const wrapper = createWrapper({ partialTranscript: mockPartialTranscript })

    expect(wrapper.find('[data-testid="result-state"]').exists()).toBe(true)
    const paragraphs = wrapper.findAll('[data-testid="paragraph"]')
    expect(paragraphs).toHaveLength(mockPartialTranscript.segments.length)
  })

  it('displays partial transcript paragraph text and speaker', () => {
    const wrapper = createWrapper({ partialTranscript: mockPartialTranscript })

    const paragraphElements = wrapper.findAll('[data-testid="paragraph"]')
    const firstParagraph = paragraphElements[0]

    expect(firstParagraph.text()).toContain('SPEAKER_00')
    expect(firstParagraph.text()).toContain('Hello, how are you today?')
  })

  it('shows "Partial Transcript (Error occurred)" heading', () => {
    const wrapper = createWrapper({ partialTranscript: mockPartialTranscript })

    expect(wrapper.text()).toContain('Partial Transcript (Error occurred)')
  })
})
