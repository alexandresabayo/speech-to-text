import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { ref } from 'vue'
import Sidebar from './Sidebar.vue'

/**
 * MockSpeakerRegistry, provided under 'speakerRegistry'.
 *
 * This isn't just a naming cleanup: Sidebar.vue injects 'speakerRegistry'
 * directly (not only by passing it to a child) and uses it as a truthiness
 * guard in getSpeakerIdsInOrder():
 *
 *   if (!speakerRegistry?.value || !props.transcript?.segments) return []
 *
 * The previous version of this file provided a registry-shaped object
 * under the retired 'speakerDisplayMapping' / 'colorAssignment' keys,
 * which Sidebar.vue never injects. That left `speakerRegistry` resolving
 * to its `null` default inside the component, so the guard above always
 * returned an empty array regardless of the transcript passed in —
 * 'displays speaker entries in legend' below asserts legendItems.length
 * === 2 against that always-empty list, so it was failing before this fix,
 * not just resting on stale scaffolding.
 */
class MockSpeakerRegistry {
  constructor() {
    this.names = {}
    this.colors = {}
  }

  initFromSegments(segments) {
    if (!segments) return
    let i = 1
    for (const seg of segments) {
      const speakerId = seg.speaker
      if (!(speakerId in this.names)) {
        this.names[speakerId] = `Speaker ${i++}`
        this.colors[speakerId] = '#E3746C'
      }
    }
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

describe('Sidebar', () => {
  let mockRegistry

  beforeEach(() => {
    mockRegistry = ref(new MockSpeakerRegistry())
  })

  const createWrapper = (props = {}) => {
    return mount(Sidebar, {
      props: {
        metadata: props.metadata || null,
        transcript: props.transcript || null
      },
      global: {
        provide: {
          speakerRegistry: mockRegistry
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

  it('renders metadata section with title', () => {
    const metadata = { filename: 'test.mp3', model: 'test-model', duration: 120 }
    const wrapper = createWrapper({ metadata })
    expect(wrapper.find('[data-testid="sidebar"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="metadata-section"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="metadata-title"]').text()).toContain('Metadata')
  })

  it('displays filename in metadata', () => {
    const metadata = { filename: 'test.mp3', model: 'test-model', duration: 120 }
    const wrapper = createWrapper({ metadata })
    expect(wrapper.find('[data-testid="metadata-filename"]').text()).toContain('test.mp3')
  })

  it('displays model in metadata', () => {
    const metadata = { filename: 'test.mp3', model: 'test-model', duration: 120 }
    const wrapper = createWrapper({ metadata })
    expect(wrapper.find('[data-testid="metadata-model"]').text()).toContain('Test Model')
  })

  it('formats duration as m:ss', () => {
    const metadata = { filename: 'test.mp3', model: 'test-model', duration: 125 }
    const wrapper = createWrapper({ metadata })
    expect(wrapper.find('[data-testid="metadata-duration"]').text()).toContain('2:05')
  })

  it('displays processing time in seconds', () => {
    const metadata = { filename: 'test.mp3', model: 'test-model', duration: 120, processing_time: 45.5 }
    const wrapper = createWrapper({ metadata })
    expect(wrapper.find('[data-testid="metadata-processing-time"]').text()).toContain('45.5s')
  })

  it('displays peak VRAM with 2 decimal places', () => {
    const metadata = {
      filename: 'test.mp3',
      model: 'test-model',
      duration: 120,
      gpu: { device_name: 'RTX 4090', peak_vram_gb: 12.345 }
    }
    const wrapper = createWrapper({ metadata })
    expect(wrapper.find('[data-testid="metadata-vram"]').text()).toContain('12.35 GB')
  })

  it('renders legend section with title', () => {
    const transcript = {
      segments: [
        { speaker: 'SPEAKER_00', text: 'Hello', start: 0, end: 1 }
      ]
    }
    mockRegistry.value.initFromSegments(transcript.segments)
    const wrapper = createWrapper({ transcript })
    expect(wrapper.find('[data-testid="legend-section"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="legend-title"]').text()).toContain('Legend')
  })

  it('displays speaker entries in legend', () => {
    const transcript = {
      segments: [
        { speaker: 'SPEAKER_00', text: 'Hello', start: 0, end: 1 },
        { speaker: 'SPEAKER_01', text: 'Hi', start: 1, end: 2 }
      ]
    }
    mockRegistry.value.initFromSegments(transcript.segments)
    const wrapper = createWrapper({ transcript })
    const legendItems = wrapper.findAll('[data-testid="legend-item"]')
    expect(legendItems.length).toBe(2)
  })

  it('renders collapse toggle button', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="collapse-toggle"]').exists()).toBe(true)
  })

  it('has correct sidebar styling classes', () => {
    const wrapper = createWrapper()
    const sidebar = wrapper.find('[data-testid="sidebar"]')
    expect(sidebar.classes()).toContain('sidebar')
  })

  it('has focus state on collapse toggle button', () => {
    const wrapper = createWrapper()
    const toggle = wrapper.find('[data-testid="collapse-toggle"]')
    expect(toggle.exists()).toBe(true)
    expect(toggle.attributes('aria-label')).toBe('Toggle sidebar')
  })

  // Replaces two near-identical tests ('toggles collapse state via button
  // click' and 'collapses and expands with toggle button') that asserted
  // the same click-twice behavior. This version keeps the one that also
  // verifies the starting collapsed state.
  it('collapses and expands with toggle button', async () => {
    const wrapper = createWrapper()
    const sidebar = wrapper.find('[data-testid="sidebar"]')
    const toggle = wrapper.find('[data-testid="collapse-toggle"]')

    expect(sidebar.classes()).toContain('collapsed')

    await toggle.trigger('click')
    expect(sidebar.classes()).not.toContain('collapsed')

    await toggle.trigger('click')
    expect(sidebar.classes()).toContain('collapsed')
  })

  it('collapse toggle has chevron that rotates when collapsed', async () => {
    const wrapper = createWrapper()
    const toggle = wrapper.find('[data-testid="collapse-toggle"]')
    const chevron = wrapper.find('.collapse-chevron')

    expect(chevron.exists()).toBe(true)
    expect(toggle.classes()).toContain('collapsed')

    await toggle.trigger('click')
    expect(toggle.classes()).not.toContain('collapsed')

    await toggle.trigger('click')
    expect(toggle.classes()).toContain('collapsed')
  })
})
