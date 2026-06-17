import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import { ref } from 'vue'
import ErrorState from './ErrorState.vue'

describe('ErrorState', () => {
  it('renders with error-state testid', () => {
    const wrapper = mount(ErrorState, {
      props: { error: 'Test error' }
    })
    expect(wrapper.find('[data-testid="error-state"]').exists()).toBe(true)
  })

  it('displays error message with correct styling', () => {
    const error = 'Processing failed'
    const wrapper = mount(ErrorState, {
      props: { error }
    })
    const errorMsg = wrapper.find('[data-testid="error-message"]')
    expect(errorMsg.exists()).toBe(true)
    expect(errorMsg.text()).toBe(error)
    expect(errorMsg.classes()).toContain('error-message')
  })

  // Replaces two tests ('has container with max-width 480px and centered
  // margin' and 'has text-align center on container') that both reduced to
  // the same class check. jsdom doesn't apply the stylesheet, so neither
  // test was actually able to verify max-width or centering — only the
  // presence of the 'text-center' class, which this single test still
  // covers honestly.
  it('applies the error-state and text-center classes to the container', () => {
    const wrapper = mount(ErrorState, {
      props: { error: 'Test error' }
    })
    expect(wrapper.classes()).toContain('error-state')
    expect(wrapper.classes()).toContain('text-center')
  })

  it('displays partial transcript sub-message when partialTranscript is provided', () => {
    const partialTranscript = { segments: [{ text: 'test' }] }
    const wrapper = mount(ErrorState, {
      props: { error: 'Test error', partialTranscript }
    })
    const subMessage = wrapper.find('[data-testid="partial-message"]')
    expect(subMessage.exists()).toBe(true)
    expect(subMessage.text()).toContain('Partial transcript available')
  })

  it('does not display partial message when no partialTranscript', () => {
    const wrapper = mount(ErrorState, {
      props: { error: 'Test error' }
    })
    const subMessage = wrapper.find('[data-testid="partial-message"]')
    expect(subMessage.exists()).toBe(false)
  })

  it('renders CTA button with "Drop a new file" text', () => {
    const wrapper = mount(ErrorState, {
      props: { error: 'Test error' }
    })
    const button = wrapper.find('[data-testid="cta-button"]')
    expect(button.exists()).toBe(true)
    expect(button.text()).toBe('Drop a new file')
  })

  it('CTA button has correct styling', () => {
    const wrapper = mount(ErrorState, {
      props: { error: 'Test error' }
    })
    const button = wrapper.find('[data-testid="cta-button"]')
    expect(button.classes()).toContain('cta-button')
  })

  it('emits retry event when CTA button is clicked', async () => {
    const wrapper = mount(ErrorState, {
      props: { error: 'Test error' }
    })
    const button = wrapper.find('[data-testid="cta-button"]')
    await button.trigger('click')
    expect(wrapper.emitted('retry')).toBeTruthy()
  })

  // 'accepts error prop' / 'accepts partialTranscript prop' were removed —
  // both only asserted that Vue passes a prop value through to
  // wrapper.props(), which is Vue's own behavior, not ErrorState's.

  // This used to be 'displays ResultState when partialTranscript is
  // available': it mounted the real (unstubbed) ResultState -> real
  // SpeakerLabel with no speakerRegistry provided anywhere in this spec
  // file. It happened not to throw only because SpeakerLabel falls back to
  // the raw speakerId via optional chaining — an accidental integration
  // test riding on a fallback path rather than a deliberate one. This
  // version provides a real registry so the test actually proves the full
  // chain (ErrorState -> ResultState -> SpeakerLabel -> speakerRegistry)
  // works end to end.
  it('renders the real ResultState with the partial transcript, using the injected speakerRegistry', () => {
    const partialTranscript = {
      segments: [{ start: 0, end: 1, speaker: 'SPEAKER_001', text: 'Hello' }]
    }
    const registry = {
      getDisplayName: (speakerId) => (speakerId === 'SPEAKER_001' ? 'Alice' : speakerId),
      getColor: () => '#E3746C',
      rename: () => {}
    }

    const wrapper = mount(ErrorState, {
      props: { error: 'Test error', partialTranscript },
      global: {
        provide: { speakerRegistry: ref(registry) }
      }
    })

    const partial = wrapper.find('[data-testid="partial-transcript"]')
    expect(partial.exists()).toBe(true)
    expect(partial.text()).toContain('Alice')
    expect(partial.text()).toContain('Hello')
  })
})
