import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { mount } from '@vue/test-utils'
import SettingsPanel from './SettingsPanel.vue'

describe('SettingsPanel', () => {
  let wrapper

  const defaultProps = {
    modelValue: {
      model: 'openai/whisper-large-v3-turbo',
      language: 'english',
      numSpeakers: 2
    }
  }

  beforeEach(() => {
    wrapper = mount(SettingsPanel, {
      props: { ...defaultProps }
    })
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  // ── Rendering ─────────────────────────────────────────────

  it('renders settings panel container', () => {
    const panel = wrapper.find('[data-testid="settings-panel"]')
    expect(panel.exists()).toBe(true)
  })

  it('renders model dropdown trigger', () => {
    const trigger = wrapper.find('[data-testid="model-trigger"]')
    expect(trigger.exists()).toBe(true)
  })

  it('renders language dropdown trigger', () => {
    const trigger = wrapper.find('[data-testid="language-trigger"]')
    expect(trigger.exists()).toBe(true)
  })

  it('renders speakers control', () => {
    const control = wrapper.find('[data-testid="speakers-control"]')
    expect(control.exists()).toBe(true)
  })

  it('renders speaker option buttons', () => {
    const buttons = wrapper.findAll('[data-testid^="speakers-"]')
    expect(buttons.length).toBeGreaterThanOrEqual(4) // speakerOptions: [1, 2, 3, 4]
  })

  // ── Initial State ──────────────────────────────────────────

  it('displays correct initial model label', () => {
    const trigger = wrapper.find('[data-testid="model-trigger"]')
    expect(trigger.text()).toContain('Whisper Large V3 Turbo')
  })

  it('displays correct initial language label', () => {
    const trigger = wrapper.find('[data-testid="language-trigger"]')
    expect(trigger.text()).toContain('English')
  })

  it('has speakers button active for initial value', () => {
    const activeButton = wrapper.find('[data-testid="speakers-2"]')
    expect(activeButton.classes()).toContain('active')
  })

  it('model dropdown starts closed', () => {
    const menu = wrapper.find('[data-testid="model-menu"]')
    expect(menu.exists()).toBe(false)
  })

  it('language dropdown starts closed', () => {
    const menu = wrapper.find('[data-testid="language-menu"]')
    expect(menu.exists()).toBe(false)
  })

  // ── Model Dropdown ─────────────────────────────────────────

  it('opens model dropdown when trigger clicked', async () => {
    const trigger = wrapper.find('[data-testid="model-trigger"]')
    await trigger.trigger('click')
    
    const menu = wrapper.find('[data-testid="model-menu"]')
    expect(menu.exists()).toBe(true)
  })

  it('closes model dropdown when trigger clicked again', async () => {
    const trigger = wrapper.find('[data-testid="model-trigger"]')
    await trigger.trigger('click')
    await trigger.trigger('click')
    
    const menu = wrapper.find('[data-testid="model-menu"]')
    expect(menu.exists()).toBe(false)
  })

  it('closes language dropdown when model dropdown opened', async () => {
    // First open language dropdown
    const langTrigger = wrapper.find('[data-testid="language-trigger"]')
    await langTrigger.trigger('click')
    expect(wrapper.find('[data-testid="language-menu"]').exists()).toBe(true)
    
    // Then open model dropdown - should close language
    const modelTrigger = wrapper.find('[data-testid="model-trigger"]')
    await modelTrigger.trigger('click')
    
    expect(wrapper.find('[data-testid="language-menu"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="model-menu"]').exists()).toBe(true)
  })

  it('selects model option and emits update', async () => {
    const trigger = wrapper.find('[data-testid="model-trigger"]')
    await trigger.trigger('click')
    
    const jsonOption = wrapper.findAll('.sp-menu-item')[1] // Second option is whisper-large-v3
    await jsonOption.trigger('click')
    
    expect(wrapper.emitted('update:modelValue')).toBeTruthy()
    expect(wrapper.emitted('update:modelValue')[0][0].model).toBe('openai/whisper-large-v3')
  })

  it('does not select unavailable model option', async () => {
    // Create wrapper with unavailable option
    const wrapperWithUnavailable = mount(SettingsPanel, {
      props: { ...defaultProps }
    })
    
    // Manually set first option to unavailable
    wrapperWithUnavailable.vm.modelOptions[0].available = false
    
    const trigger = wrapperWithUnavailable.find('[data-testid="model-trigger"]')
    await trigger.trigger('click')
    
    const firstOption = wrapperWithUnavailable.findAll('.sp-menu-item')[0]
    await firstOption.trigger('click')
    
    // Should not emit since option is unavailable
    expect(wrapperWithUnavailable.emitted('update:modelValue')).toBeFalsy()
  })

  it('closes model dropdown after selection', async () => {
    const trigger = wrapper.find('[data-testid="model-trigger"]')
    await trigger.trigger('click')
    expect(wrapper.find('[data-testid="model-menu"]').exists()).toBe(true)
    
    const firstOption = wrapper.findAll('.sp-menu-item')[0]
    await firstOption.trigger('click')
    
    expect(wrapper.find('[data-testid="model-menu"]').exists()).toBe(false)
  })

  // ── Language Dropdown ───────────────────────────────────────

  it('opens language dropdown when trigger clicked', async () => {
    const trigger = wrapper.find('[data-testid="language-trigger"]')
    await trigger.trigger('click')
    
    const menu = wrapper.find('[data-testid="language-menu"]')
    expect(menu.exists()).toBe(true)
  })

  it('closes language dropdown when trigger clicked again', async () => {
    const trigger = wrapper.find('[data-testid="language-trigger"]')
    await trigger.trigger('click')
    await trigger.trigger('click')
    
    const menu = wrapper.find('[data-testid="language-menu"]')
    expect(menu.exists()).toBe(false)
  })

  it('closes model dropdown when language dropdown opened', async () => {
    const modelTrigger = wrapper.find('[data-testid="model-trigger"]')
    await modelTrigger.trigger('click')
    expect(wrapper.find('[data-testid="model-menu"]').exists()).toBe(true)
    
    const langTrigger = wrapper.find('[data-testid="language-trigger"]')
    await langTrigger.trigger('click')
    
    expect(wrapper.find('[data-testid="model-menu"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="language-menu"]').exists()).toBe(true)
  })

  it('selects language option and emits update', async () => {
    const trigger = wrapper.find('[data-testid="language-trigger"]')
    await trigger.trigger('click')
    
    const frenchOption = wrapper.findAll('.sp-menu-item')[1] // Second option is French
    await frenchOption.trigger('click')
    
    expect(wrapper.emitted('update:modelValue')).toBeTruthy()
    expect(wrapper.emitted('update:modelValue')[0][0].language).toBe('french')
  })

  it('closes language dropdown after selection', async () => {
    const trigger = wrapper.find('[data-testid="language-trigger"]')
    await trigger.trigger('click')
    expect(wrapper.find('[data-testid="language-menu"]').exists()).toBe(true)
    
    const firstOption = wrapper.findAll('.sp-menu-item')[0]
    await firstOption.trigger('click')
    
    expect(wrapper.find('[data-testid="language-menu"]').exists()).toBe(false)
  })

  // ── Speakers Control ───────────────────────────────────────

  it('selects speaker option and emits update', async () => {
    const speaker3 = wrapper.find('[data-testid="speakers-3"]')
    await speaker3.trigger('click')
    
    expect(wrapper.emitted('update:modelValue')).toBeTruthy()
    expect(wrapper.emitted('update:modelValue')[0][0].numSpeakers).toBe(3)
  })

  it('updates active speaker button when selected', async () => {
    const speaker3 = wrapper.find('[data-testid="speakers-3"]')
    await speaker3.trigger('click')
    
    expect(speaker3.classes()).toContain('active')
    expect(wrapper.find('[data-testid="speakers-2"]').classes()).not.toContain('active')
  })

  // ── Chevron Rotation ───────────────────────────────────────

  it('model chevron rotates when dropdown opens', async () => {
    const trigger = wrapper.find('[data-testid="model-trigger"]')
    
    // Initially dropdown is closed - no open class
    expect(wrapper.find('.sp-dropdown.open').exists()).toBe(false)
    
    await trigger.trigger('click')
    
    // After click, dropdown should have open class which triggers chevron rotation
    expect(wrapper.find('.sp-dropdown.open').exists()).toBe(true)
  })

  it('language chevron rotates when dropdown opens', async () => {
    const trigger = wrapper.find('[data-testid="language-trigger"]')
    
    expect(wrapper.findAll('.sp-dropdown.open').length).toBe(0)
    
    await trigger.trigger('click')
    
    expect(wrapper.findAll('.sp-dropdown.open').length).toBe(1)
  })

  // ── Props ───────────────────────────────────────────────────

  it('accepts initial modelValue prop', () => {
    const customProps = {
      modelValue: {
        model: 'openai/whisper-large-v3',
        language: 'french',
        numSpeakers: 4
      }
    }
    const customWrapper = mount(SettingsPanel, { props: customProps })
    
    expect(customWrapper.find('[data-testid="model-trigger"]').text()).toContain('Whisper Large V3')
    expect(customWrapper.find('[data-testid="language-trigger"]').text()).toContain('French')
    expect(customWrapper.find('[data-testid="speakers-4"]').classes()).toContain('active')
  })

  // ── Outside Click ──────────────────────────────────────────

  it('closes dropdowns when clicking outside', async () => {
    const trigger = wrapper.find('[data-testid="model-trigger"]')
    await trigger.trigger('click')
    expect(wrapper.find('[data-testid="model-menu"]').exists()).toBe(true)
    
    // Simulate click on body (outside of .sp-control)
    const body = document.body
    const event = new MouseEvent('click', { bubbles: true, cancelable: true })
    body.dispatchEvent(event)
    
    await wrapper.vm.$nextTick()
    
    // Dropdown should be closed after outside click
    expect(wrapper.find('[data-testid="model-menu"]').exists()).toBe(false)
  })
})
