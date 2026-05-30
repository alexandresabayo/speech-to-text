import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { ref } from 'vue'
import SpeakerLabel from './SpeakerLabel.vue'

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

describe('SpeakerLabel', () => {
  let mockMapping

  beforeEach(() => {
    mockMapping = ref(new MockSpeakerDisplayMapping())
  })

  const createWrapper = (props = {}, mockSpeakerDisplayMapping = null) => {
    return mount(SpeakerLabel, {
      props: {
        speakerId: 'SPEAKER_00',
        ...props
      },
      global: {
        provide: {
          speakerDisplayMapping: mockSpeakerDisplayMapping || mockMapping
        }
      }
    })
  }

  it('displays the speaker ID when no mapping exists', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="speaker-label"]').text()).toContain('SPEAKER_00')
  })

  it('displays the display name from mapping', () => {
    mockMapping.value.mappings = { 'SPEAKER_00': 'Alice' }
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="speaker-label"]').text()).toContain('Alice')
  })

  it('does not show pencil icon regardless of isFirstOccurrence', () => {
    const wrapperTrue = createWrapper({ isFirstOccurrence: true })
    expect(wrapperTrue.find('[data-testid="pencil-icon"]').exists()).toBe(false)
    const wrapperFalse = createWrapper({ isFirstOccurrence: false })
    expect(wrapperFalse.find('[data-testid="pencil-icon"]').exists()).toBe(false)
  })

  it('has hover underline and text color on speaker name span', async () => {
    const wrapper = createWrapper()
    const span = wrapper.find('.speaker-label span')
    expect(span.exists()).toBe(true)
    expect(span.classes()).toContain('speaker-name')
  })

  it('enters edit mode on click', async () => {
    const wrapper = createWrapper()
    // Find the clickable span (the one with @click handler, which is the first child span)
    const clickableSpan = wrapper.find('.speaker-label span')
    await clickableSpan.trigger('click')
    expect(wrapper.find('[data-testid="speaker-edit-input"]').exists()).toBe(true)
  })

  it('pre-fills edit input with current display name', async () => {
    mockMapping.value.mappings = { 'SPEAKER_00': 'Alice' }
    const wrapper = createWrapper()
    const clickableSpan = wrapper.find('.speaker-label span')
    await clickableSpan.trigger('click')
    const input = wrapper.find('[data-testid="speaker-edit-input"]')
    expect(input.element.value).toBe('Alice')
  })

  it('saves on Enter key', async () => {
    const wrapper = createWrapper()
    const clickableSpan = wrapper.find('.speaker-label span')
    await clickableSpan.trigger('click')
    await wrapper.vm.$nextTick()
    const input = wrapper.find('[data-testid="speaker-edit-input"]')
    await input.setValue('Bob')
    // Trigger keydown with Enter key
    await input.trigger('keydown', { key: 'Enter', preventDefault: vi.fn() })
    // Need to wait for the saveEdit function to complete
    await wrapper.vm.$nextTick()
    await wrapper.vm.$nextTick()
    // The mapping should have been updated
    expect(mockMapping.value.mappings['SPEAKER_00']).toBe('Bob')
  })

  it('cancels on Escape key', async () => {
    const wrapper = createWrapper()
    const clickableSpan = wrapper.find('.speaker-label span')
    await clickableSpan.trigger('click')
    await wrapper.vm.$nextTick()
    const input = wrapper.find('[data-testid="speaker-edit-input"]')
    await input.setValue('Bob')
    await input.trigger('keydown.escape')
    // Need to wait for the cancelEdit function to complete
    await wrapper.vm.$nextTick()
    await wrapper.vm.$nextTick()
    // The mapping should NOT have been updated
    expect(mockMapping.value.mappings['SPEAKER_00']).toBeUndefined()
  })

  it('saves on blur', async () => {
    const wrapper = createWrapper()
    const clickableSpan = wrapper.find('.speaker-label span')
    await clickableSpan.trigger('click')
    await wrapper.vm.$nextTick()
    const input = wrapper.find('[data-testid="speaker-edit-input"]')
    await input.setValue('Bob')
    await input.trigger('blur')
    // Need to wait for the saveEdit function to complete
    await wrapper.vm.$nextTick()
    await wrapper.vm.$nextTick()
    // The mapping should have been updated
    expect(mockMapping.value.mappings['SPEAKER_00']).toBe('Bob')
  })

  it('reverts to raw ID when empty name is saved', async () => {
    mockMapping.value.mappings = { 'SPEAKER_00': 'Alice' }
    const wrapper = createWrapper()
    const clickableSpan = wrapper.find('.speaker-label span')
    await clickableSpan.trigger('click')
    await wrapper.vm.$nextTick()
    const input = wrapper.find('[data-testid="speaker-edit-input"]')
    await input.setValue('')
    await input.trigger('blur')
    // Need to wait for the saveEdit function to complete
    await wrapper.vm.$nextTick()
    await wrapper.vm.$nextTick()
    // The mapping should have been removed
    expect('SPEAKER_00' in mockMapping.value.mappings).toBe(false)
  })
})
