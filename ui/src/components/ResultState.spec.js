import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import ResultState from './ResultState.vue'

const mockTranscript = {
  segments: [
    { start: 0.0, end: 2.5, text: "Hello, how are you today?", speaker: "SPEAKER_00" },
    { start: 2.5, end: 4.0, text: "I'm doing well, thank you.", speaker: "SPEAKER_01" },
    { start: 4.0, end: 6.5, text: "That's great to hear!", speaker: "SPEAKER_00" }
  ]
}

describe('ResultState', () => {
  const createWrapper = (props = {}, provide = {}) => {
    return mount(ResultState, {
      props,
      global: {
        provide,
        stubs: {
          SpeakerLabel: {
            template: '<span><strong>{{ speakerId }}</strong><span v-if="isFirstOccurrence">✏️</span></span>',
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
    const segments = wrapper.findAll('[data-testid="segment"]')
    expect(segments).toHaveLength(mockTranscript.segments.length)
  })

  it('displays segment text and speaker', () => {
    const wrapper = createWrapper({ transcript: mockTranscript })
    
    const segmentElements = wrapper.findAll('[data-testid="segment"]')
    const firstSegment = segmentElements[0]
    
    expect(firstSegment.text()).toContain('SPEAKER_00')
    expect(firstSegment.text()).toContain('Hello, how are you today?')
  })

  it('displays all segments in order', () => {
    const wrapper = createWrapper({ transcript: mockTranscript })
    
    const segmentElements = wrapper.findAll('[data-testid="segment"]')
    expect(segmentElements[0].text()).toContain(mockTranscript.segments[0].text)
    expect(segmentElements[1].text()).toContain(mockTranscript.segments[1].text)
    expect(segmentElements[2].text()).toContain(mockTranscript.segments[2].text)
  })
})
