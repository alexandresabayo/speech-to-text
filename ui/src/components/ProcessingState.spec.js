import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import ProcessingState from './ProcessingState.vue'

describe('ProcessingState', () => {
  const defaultProps = {
    currentStep: null,
    currentStepLabel: null,
    currentChunk: null,
    totalChunks: null,
    chunkElapsed: null,
    chunkDuration: null,
    settings: {}
  }

  it('renders processing state container', () => {
    const wrapper = mount(ProcessingState, { props: defaultProps })
    expect(wrapper.find('[data-testid="processing-state"]').exists()).toBe(true)
  })

  it('renders waveform with 20 bars', () => {
    const wrapper = mount(ProcessingState, { props: defaultProps })
    const bars = wrapper.findAll('[data-testid="waveform-bar"]')
    expect(bars.length).toBe(20)
  })

  it('renders live dot indicator', () => {
    const wrapper = mount(ProcessingState, { props: defaultProps })
    expect(wrapper.find('[data-testid="live-dot"]').exists()).toBe(true)
  })

  it('renders step label when provided', () => {
    const props = { ...defaultProps, currentStep: 1, currentStepLabel: 'Automatic Speech Recognition' }
    const wrapper = mount(ProcessingState, { props })
    const stepLabel = wrapper.find('[data-testid="step-label"]')
    expect(stepLabel.exists()).toBe(true)
    expect(stepLabel.text()).toContain('Automatic Speech Recognition')
  })

  it('renders chunk info when provided', () => {
    const props = {
      ...defaultProps,
      currentChunk: 2,
      totalChunks: 10,
      chunkElapsed: 30,
      chunkDuration: 60
    }
    const wrapper = mount(ProcessingState, { props })
    const chunkLabel = wrapper.find('[data-testid="chunk-label"]')
    expect(chunkLabel.exists()).toBe(true)
    expect(chunkLabel.text()).toContain('chunk 3 / 10')
  })

  it('renders progress bar', () => {
    const wrapper = mount(ProcessingState, { props: defaultProps })
    expect(wrapper.find('[data-testid="progress-bar"]').exists()).toBe(true)
  })

  it('calculates progress percentage from chunk values', () => {
    const props = { ...defaultProps, currentChunk: 2, totalChunks: 10 }
    const wrapper = mount(ProcessingState, { props })
    const progressBar = wrapper.find('[data-testid="progress-bar-fill"]')
    expect(progressBar.exists()).toBe(true)
    // chunk 2 (0-indexed) + 1 = 3, so 3/10 = 30%
    expect(progressBar.attributes('style')).toContain('width: 30%')
  })

  it('renders settings display when model provided', () => {
    const props = { ...defaultProps, settings: { model: 'whisper-1', language: 'en', numSpeakers: 2 } }
    const wrapper = mount(ProcessingState, { props })
    
    expect(wrapper.find('[data-testid="settings-model"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="settings-language"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="settings-speakers"]').exists()).toBe(true)
  })

  it('displays model name in settings', () => {
    const props = { ...defaultProps, settings: { model: 'whisper-1' } }
    const wrapper = mount(ProcessingState, { props })
    const modelSetting = wrapper.find('[data-testid="settings-model"]')
    expect(modelSetting.text()).toContain('Whisper 1')
  })

  it('displays language in settings', () => {
    const props = { ...defaultProps, settings: { language: 'French' } }
    const wrapper = mount(ProcessingState, { props })
    const languageSetting = wrapper.find('[data-testid="settings-language"]')
    expect(languageSetting.text()).toContain('French')
  })

  it('displays numSpeakers count in settings', () => {
    const props = { ...defaultProps, settings: { numSpeakers: 3 } }
    const wrapper = mount(ProcessingState, { props })
    const speakersSetting = wrapper.find('[data-testid="settings-speakers"]')
    expect(speakersSetting.text()).toContain('3')
  })
})
