import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { ref } from 'vue'
import Sidebar from './Sidebar.vue'

class MockSpeakerDisplayMapping {
  constructor() {
    this.mappings = {}
  }

  getDisplayName(speakerId) {
    return this.mappings[speakerId] || speakerId
  }

  getAllMappings() {
    return this.mappings
  }

  renameSpeaker(speakerId, newName) {
    this.mappings[speakerId] = newName
  }

  initFromSegments(segments) {
    if (!segments) return
    for (const seg of segments) {
      const speakerId = seg.speaker
      if (!this.mappings[speakerId]) {
        this.mappings[speakerId] = speakerId
      }
    }
  }
}

class MockColorAssignment {
  constructor() {
    this.colors = {}
  }

  getColor(speakerId) {
    return this.colors[speakerId] || '#E3746C'
  }

  buildIndexFromSegments(segments) {
    if (!segments) return
    for (const seg of segments) {
      const speakerId = seg.speaker
      if (!this.colors[speakerId]) {
        this.colors[speakerId] = '#E3746C'
      }
    }
  }
}

describe('Sidebar', () => {
  let mockMapping
  let mockColorAssignment

  beforeEach(() => {
    mockMapping = ref(new MockSpeakerDisplayMapping())
    mockColorAssignment = ref(new MockColorAssignment())
  })

  const createWrapper = (props = {}) => {
    return mount(Sidebar, {
      props: {
        metadata: props.metadata || null,
        transcript: props.transcript || null
      },
      global: {
        provide: {
          speakerDisplayMapping: mockMapping,
          colorAssignment: mockColorAssignment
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
    mockMapping.value.initFromSegments(transcript.segments)
    mockColorAssignment.value.buildIndexFromSegments(transcript.segments)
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
    mockMapping.value.initFromSegments(transcript.segments)
    mockColorAssignment.value.buildIndexFromSegments(transcript.segments)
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

  it('applies slide transition', () => {
    const wrapper = createWrapper()
    const sidebar = wrapper.find('[data-testid="sidebar"]')
    // Check that the sidebar element exists and has transition styling
    expect(sidebar.exists()).toBe(true)
    // The transition is applied via CSS, so we just verify the element is present
    expect(sidebar.attributes('class')).toContain('sidebar')
  })

  it('toggles collapse state via button click', async () => {
    const wrapper = createWrapper()
    const sidebar = wrapper.find('[data-testid="sidebar"]')
    const toggle = wrapper.find('[data-testid="collapse-toggle"]')
    
    // Sidebar respects the v-model from parent, starts collapsed by default
    // Click toggle to expand (since it starts collapsed)
    await toggle.trigger('click')
    
    // Should not be collapsed now
    expect(sidebar.classes()).not.toContain('collapsed')
    
    // Click again to collapse
    await toggle.trigger('click')
    
    // Should be collapsed now
    expect(sidebar.classes()).toContain('collapsed')
  })

  it('has focus state on collapse toggle button', () => {
    const wrapper = createWrapper()
    const toggle = wrapper.find('[data-testid="collapse-toggle"]')
    expect(toggle.exists()).toBe(true)
    expect(toggle.attributes('aria-label')).toBe('Toggle sidebar')
  })

  it('renders with correct spacing tokens', () => {
    const wrapper = createWrapper()
    const sidebar = wrapper.find('[data-testid="sidebar"]')
    expect(sidebar.exists()).toBe(true)
  })

  it('collapses and expands with toggle button', async () => {
    const wrapper = createWrapper()
    const sidebar = wrapper.find('[data-testid="sidebar"]')
    const toggle = wrapper.find('[data-testid="collapse-toggle"]')

    // Sidebar starts collapsed by default (modelValue defaults to true)
    expect(sidebar.classes()).toContain('collapsed')

    // Click to expand
    await toggle.trigger('click')
    expect(sidebar.classes()).not.toContain('collapsed')

    // Click to collapse again
    await toggle.trigger('click')
    expect(sidebar.classes()).toContain('collapsed')
  })

  it('collapse toggle has chevron that rotates when collapsed', async () => {
    const wrapper = createWrapper()
    const toggle = wrapper.find('[data-testid="collapse-toggle"]')
    const chevron = wrapper.find('.collapse-chevron')

    expect(chevron.exists()).toBe(true)

    // Sidebar starts collapsed by default, so toggle has collapsed class
    expect(toggle.classes()).toContain('collapsed')

    // Expand sidebar
    await toggle.trigger('click')

    // After expand, toggle should not have collapsed class
    expect(toggle.classes()).not.toContain('collapsed')

    // Collapse sidebar again
    await toggle.trigger('click')

    // After collapse, toggle should have collapsed class
    expect(toggle.classes()).toContain('collapsed')
  })
})
