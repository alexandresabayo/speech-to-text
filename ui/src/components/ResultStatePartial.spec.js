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

const mockPartialTranscript = {
  segments: [
    { start: 0.0, end: 2.5, text: "Hello, how are you today?", speaker: "SPEAKER_00" },
    { start: 2.5, end: 4.0, text: "I'm doing well, thank you.", speaker: "SPEAKER_01" }
  ]
}

const mockColorAssignment = new MockColorAssignment()
mockColorAssignment.buildIndexFromSegments(mockPartialTranscript.segments)
const mockSpeakerDisplayMapping = ref(new MockSpeakerDisplayMapping())

describe('ResultState with partial transcript', () => {
  const createWrapper = (props = {}) => {
    return mount(ResultState, {
      props,
      global: {
        provide: {
          speakerDisplayMapping: mockSpeakerDisplayMapping,
          colorAssignment: ref(mockColorAssignment)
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
