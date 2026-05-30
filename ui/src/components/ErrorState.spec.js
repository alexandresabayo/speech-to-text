import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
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

  it('has container with max-width 480px and centered margin', () => {
    const wrapper = mount(ErrorState, {
      props: { error: 'Test error' }
    })
    const container = wrapper.find('[data-testid="error-state"]')
    const styles = container.attributes('style') || ''
    expect(styles).toContain('max-width')
    expect(styles).toContain('480px')
    expect(styles).toContain('margin')
    expect(wrapper.classes()).toContain('error-state')
  })

  it('has text-align center on container', () => {
    const wrapper = mount(ErrorState, {
      props: { error: 'Test error' }
    })
    const container = wrapper.find('[data-testid="error-state"]')
    expect(container.classes()).toContain('text-center')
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

  it('accepts error prop', () => {
    const error = 'Test error message'
    const wrapper = mount(ErrorState, {
      props: { error }
    })
    expect(wrapper.props('error')).toBe(error)
  })

  it('accepts partialTranscript prop', () => {
    const partialTranscript = { segments: [] }
    const wrapper = mount(ErrorState, {
      props: { error: 'Test error', partialTranscript }
    })
    expect(wrapper.props('partialTranscript')).toEqual(partialTranscript)
  })

  it('displays ResultState when partialTranscript is available', () => {
    const partialTranscript = { segments: [{ speaker: 'SPEAKER_001', text: 'Hello' }] }
    const wrapper = mount(ErrorState, {
      props: { error: 'Test error', partialTranscript }
    })
    // ResultState should be rendered with partial transcript
    expect(wrapper.find('[data-testid="partial-transcript"]').exists()).toBe(true)
  })
})
