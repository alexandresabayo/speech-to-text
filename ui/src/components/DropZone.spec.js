import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import DropZone from './DropZone.vue'

describe('DropZone', () => {
  it('renders a drop zone area', () => {
    const wrapper = mount(DropZone)
    expect(wrapper.find('[data-testid="drop-zone"]').exists()).toBe(true)
  })

  it('emits file-dropped event when valid audio file is dropped', async () => {
    const wrapper = mount(DropZone)
    const file = new File(['audio data'], 'test.wav', { type: 'audio/wav' })
    const dropEvent = {
      dataTransfer: {
        files: [file]
      }
    }

    await wrapper.find('[data-testid="drop-zone"]').trigger('drop', dropEvent)
    
    expect(wrapper.emitted('file-dropped')).toBeTruthy()
    expect(wrapper.emitted('file-dropped')[0]).toEqual([file])
  })

  it('does not emit event for non-audio files', async () => {
    const wrapper = mount(DropZone)
    const file = new File(['text data'], 'test.txt', { type: 'text/plain' })
    const dropEvent = {
      dataTransfer: {
        files: [file]
      }
    }

    await wrapper.find('[data-testid="drop-zone"]').trigger('drop', dropEvent)
    
    expect(wrapper.emitted('file-dropped')).toBeFalsy()
  })

  it('accepts WAV, FLAC, OGG, MP3, M4A file extensions', async () => {
    const extensions = ['.wav', '.flac', '.ogg', '.mp3', '.m4a']
    
    for (const ext of extensions) {
      const wrapper = mount(DropZone)
      const file = new File(['audio'], `test${ext}`, { type: `audio/${ext.substring(1)}` })
      const dropEvent = {
        dataTransfer: { files: [file] }
      }
      await wrapper.find('[data-testid="drop-zone"]').trigger('drop', dropEvent)
      expect(wrapper.emitted('file-dropped')).toBeTruthy()
    }
  })
})
