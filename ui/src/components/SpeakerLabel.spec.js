import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { ref } from 'vue'
import SpeakerLabel from './SpeakerLabel.vue'

/**
 * Minimal stand-in for SpeakerRegistry.
 *
 * SpeakerLabel.vue talks to the registry through exactly three methods —
 * getDisplayName, getColor, and rename — all accessed via
 * `speakerRegistry?.value?.X(...)`. This mock implements only that surface,
 * provided under the 'speakerRegistry' key the component actually injects
 * (see ui/src/utils/SpeakerRegistry.js, which merged the old
 * SpeakerDisplayMapping + ColorAssignment injectables into one).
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

describe('SpeakerLabel', () => {
  let mockRegistry

  beforeEach(() => {
    mockRegistry = ref(new MockSpeakerRegistry())
  })

  const createWrapper = (props = {}) => {
    return mount(SpeakerLabel, {
      props: {
        speakerId: 'SPEAKER_00',
        ...props
      },
      global: {
        provide: {
          speakerRegistry: mockRegistry
        }
      }
    })
  }

  it('displays the speaker ID when no mapping exists', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="speaker-name"]').text()).toContain('SPEAKER_00')
  })

  it('displays the display name from the registry', () => {
    mockRegistry.value.names = { SPEAKER_00: 'Alice' }
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="speaker-name"]').text()).toContain('Alice')
  })

  it('falls back to the raw speaker ID when no registry is injected', () => {
    // No `provide` at all — exercises the
    // `speakerRegistry?.value?.getDisplayName(...) ?? props.speakerId`
    // fallback chain directly. This is the exact path that let the old
    // tests pass for the wrong reason when the provide key was mismatched.
    const wrapper = mount(SpeakerLabel, {
      props: { speakerId: 'SPEAKER_00' }
    })
    expect(wrapper.find('[data-testid="speaker-name"]').text()).toContain('SPEAKER_00')
  })

  it('applies the registry color to the speaker name', () => {
    mockRegistry.value.colors = { SPEAKER_00: '#FF0000' }
    const wrapper = createWrapper()
    const span = wrapper.find('[data-testid="speaker-name"]')
    expect(span.element.style.color).toBe('rgb(255, 0, 0)')
  })

  it('has speaker name with correct class', () => {
    const wrapper = createWrapper()
    const span = wrapper.find('[data-testid="speaker-name"]')
    expect(span.exists()).toBe(true)
    expect(span.classes()).toContain('speaker-name')
  })

  it('enters edit mode on click', async () => {
    const wrapper = createWrapper()
    const clickableSpan = wrapper.find('[data-testid="speaker-name"]')
    await clickableSpan.trigger('click')
    expect(wrapper.find('[data-testid="speaker-edit-input"]').exists()).toBe(true)
  })

  it('pre-fills edit input with current display name', async () => {
    mockRegistry.value.names = { SPEAKER_00: 'Alice' }
    const wrapper = createWrapper()
    const clickableSpan = wrapper.find('[data-testid="speaker-name"]')
    await clickableSpan.trigger('click')
    const input = wrapper.find('[data-testid="speaker-edit-input"]')
    expect(input.element.value).toBe('Alice')
  })

  it('saves on Enter key', async () => {
    const wrapper = createWrapper()
    const clickableSpan = wrapper.find('[data-testid="speaker-name"]')
    await clickableSpan.trigger('click')
    const input = wrapper.find('[data-testid="speaker-edit-input"]')
    await input.setValue('Bob')
    await input.trigger('keydown', { key: 'Enter', preventDefault: vi.fn() })

    expect(mockRegistry.value.getDisplayName('SPEAKER_00')).toBe('Bob')
    expect(wrapper.find('[data-testid="speaker-edit-input"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="speaker-name"]').text()).toContain('Bob')
  })

  it('cancels on Escape key without saving', async () => {
    const wrapper = createWrapper()
    const clickableSpan = wrapper.find('[data-testid="speaker-name"]')
    await clickableSpan.trigger('click')
    const input = wrapper.find('[data-testid="speaker-edit-input"]')
    await input.setValue('Bob')
    await input.trigger('keydown', { key: 'Escape' })
    await wrapper.vm.$nextTick()

    expect(mockRegistry.value.getDisplayName('SPEAKER_00')).toBe('SPEAKER_00')
    expect(wrapper.find('[data-testid="speaker-edit-input"]').exists()).toBe(false)
  })

  it('saves on blur', async () => {
    const wrapper = createWrapper()
    const clickableSpan = wrapper.find('[data-testid="speaker-name"]')
    await clickableSpan.trigger('click')
    const input = wrapper.find('[data-testid="speaker-edit-input"]')
    await input.setValue('Bob')
    await input.trigger('blur')

    expect(mockRegistry.value.getDisplayName('SPEAKER_00')).toBe('Bob')
  })

  it('reverts to raw ID when empty name is saved', async () => {
    mockRegistry.value.names = { SPEAKER_00: 'Alice' }
    const wrapper = createWrapper()
    const clickableSpan = wrapper.find('[data-testid="speaker-name"]')
    await clickableSpan.trigger('click')
    const input = wrapper.find('[data-testid="speaker-edit-input"]')
    await input.setValue('')
    await input.trigger('blur')

    expect(mockRegistry.value.getDisplayName('SPEAKER_00')).toBe('SPEAKER_00')
  })
})
