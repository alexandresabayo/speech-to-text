import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import ResultState from './ResultState.vue'

const mockPartialTranscript = {
  segments: [
    { start: 0.0, end: 2.5, text: "Hello, how are you today?", speaker: "SPEAKER_00" },
    { start: 2.5, end: 4.0, text: "I'm doing well, thank you.", speaker: "SPEAKER_01" }
  ]
}

describe('ResultState with partial transcript', () => {
  const createWrapper = (props = {}) => {
    return mount(ResultState, {
      props,
      global: {
        stubs: {
          SpeakerLabel: {
            template: '<span><strong>{{ speakerId }}</strong><span v-if="isFirstOccurrence">✏️</span></span>',
            props: ['speakerId', 'isFirstOccurrence']
          }
        }
      }
    })
  }

  it('renders partial transcript segments when provided', () => {
    const wrapper = createWrapper({ partialTranscript: mockPartialTranscript })
    
    expect(wrapper.find('[data-testid="result-state"]').exists()).toBe(true)
    const segments = wrapper.findAll('[data-testid="segment"]')
    expect(segments).toHaveLength(mockPartialTranscript.segments.length)
  })

  it('displays partial transcript segment text and speaker', () => {
    const wrapper = createWrapper({ partialTranscript: mockPartialTranscript })
    
    const segmentElements = wrapper.findAll('[data-testid="segment"]')
    const firstSegment = segmentElements[0]
    
    expect(firstSegment.text()).toContain('SPEAKER_00')
    expect(firstSegment.text()).toContain('Hello, how are you today?')
  })

  it('shows "Partial Transcript (Error occurred)" heading', () => {
    const wrapper = createWrapper({ partialTranscript: mockPartialTranscript })
    
    expect(wrapper.text()).toContain('Partial Transcript (Error occurred)')
  })
})
