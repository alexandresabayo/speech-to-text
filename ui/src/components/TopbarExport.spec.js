import { describe, it, expect, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import Topbar from './Topbar.vue'

/**
 * Minimal SpeakerRegistry stand-in, provided under 'speakerRegistry'.
 *
 * Topbar.vue injects 'speakerRegistry' and hands it straight to
 * useExporter(), which calls getDisplayName() when rendering TXT/SRT
 * exports. The previous version of this file provided a registry-shaped
 * object under the retired 'speakerDisplayMapping' / 'colorAssignment'
 * keys — harmless only because no test in this file actually triggered an
 * export. 'copies TXT export using the display names from the injected
 * speakerRegistry' below is new: it's the first test in this file that
 * gives the fixture an actual reason to exist.
 */
function createMockRegistry(displayNames = {}) {
  return {
    getDisplayName: (speakerId) => displayNames[speakerId] ?? speakerId,
    getColor: () => '#E3746C'
  }
}

describe('Topbar Export Controls', () => {
  const createWrapper = (props = {}, registry = createMockRegistry()) => {
    return mount(Topbar, {
      global: {
        provide: {
          speakerRegistry: { value: registry }
        }
      },
      props: {
        transcript: null,
        partialTranscript: null,
        metadata: null,
        paragraphs: null,
        ...props
      }
    })
  }

  it('renders topbar with app name', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="topbar"]').exists()).toBe(true)
    expect(wrapper.find('.app-name').text()).toBe('Speech to text')
  })

  it('does not show export controls when no result is available', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="export-controls"]').exists()).toBe(false)
  })

  it('renders export controls when transcript is available', () => {
    const wrapper = createWrapper({
      transcript: {
        segments: [
          { start: 0, end: 1, text: 'test transcript', speaker: 'SPEAKER_00' }
        ]
      },
      metadata: { filename: 'test.mp3', model: 'test-model' },
      paragraphs: 'SPEAKER_00: test transcript'
    })
    expect(wrapper.find('[data-testid="export-controls"]').exists()).toBe(true)
  })

  it('renders format dropdown trigger defaulting to TXT', () => {
    const wrapper = createWrapper({
      transcript: { segments: [] },
      metadata: { filename: 'test.mp3' }
    })
    const trigger = wrapper.find('[data-testid="format-trigger"]')
    expect(trigger.exists()).toBe(true)
    expect(trigger.text()).toContain('TXT')
  })

  it('renders copy and download buttons', () => {
    const wrapper = createWrapper({
      transcript: { segments: [] },
      metadata: { filename: 'test.mp3' }
    })
    expect(wrapper.find('[data-testid="copy-button"]').text()).toBe('Copy')
    expect(wrapper.find('[data-testid="download-button"]').text()).toBe('Download')
  })

  it('shows export controls when partialTranscript is available', () => {
    const wrapper = createWrapper({
      partialTranscript: {
        segments: [
          { start: 0, end: 1, text: 'partial', speaker: 'SPEAKER_00' }
        ]
      }
    })
    expect(wrapper.find('[data-testid="export-controls"]').exists()).toBe(true)
  })

  it('renders connectivity dot', () => {
    const wrapper = createWrapper()
    expect(wrapper.find('[data-testid="connectivity-dot"]').exists()).toBe(true)
  })

  it('copies TXT export using the display names from the injected speakerRegistry', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true })

    const wrapper = createWrapper(
      {
        transcript: { segments: [{ start: 0, end: 1, text: 'hi', speaker: 'SPEAKER_00' }] },
        metadata: { filename: 'test.mp3', model: 'test-model', duration: 1.2, processing_time: 0.5 },
        paragraphs: '[0.00] SPEAKER_00: hi'
      },
      createMockRegistry({ SPEAKER_00: 'Alice' })
    )

    await wrapper.find('[data-testid="copy-button"]').trigger('click')
    await flushPromises()

    expect(writeText).toHaveBeenCalledTimes(1)
    const copied = writeText.mock.calls[0][0]
    expect(copied).toContain('Alice: hi')
    expect(copied).not.toContain('SPEAKER_00:')
  })
})
