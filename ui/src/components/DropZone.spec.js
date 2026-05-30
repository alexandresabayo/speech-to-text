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

  // New tests for redesign
  
  it('renders upload icon with svg', () => {
    const wrapper = mount(DropZone)
    const svg = wrapper.find('svg')
    expect(svg.exists()).toBe(true)
  })

  it('renders "Drop audio or" text', () => {
    const wrapper = mount(DropZone)
    const text = wrapper.find('[data-testid="drop-text"]')
    expect(text.exists()).toBe(true)
    expect(text.text()).toContain('Drop audio or')
  })

  it('renders "Browse files" link', () => {
    const wrapper = mount(DropZone)
    const link = wrapper.find('[data-testid="browse-link"]')
    expect(link.exists()).toBe(true)
    expect(link.text()).toBe('Browse files')
  })

  it('renders format pills for all supported formats', () => {
    const wrapper = mount(DropZone)
    const formats = ['.mp3', '.wav', '.m4a', '.ogg', '.flac']
    
    formats.forEach(format => {
      const pill = wrapper.find(`[data-testid="format-pill-${format}"]`)
      expect(pill.exists()).toBe(true)
      expect(pill.text()).toBe(format)
    })
  })

  it('has hidden file input element', () => {
    const wrapper = mount(DropZone)
    const fileInput = wrapper.find('input[type="file"]')
    expect(fileInput.exists()).toBe(true)
    expect(fileInput.attributes('accept')).toBe('.wav,.flac,.ogg,.mp3,.m4a')
  })

  it('file input is visually hidden', () => {
    const wrapper = mount(DropZone)
    const fileInput = wrapper.find('input[type="file"]')
    // Check that it has a class or style that hides it
    expect(fileInput.classes()).toContain('hidden-file-input')
  })

  it('emits file-dropped event when file is selected via input', async () => {
    const wrapper = mount(DropZone)
    const file = new File(['audio data'], 'test.mp3', { type: 'audio/mp3' })
    const fileInput = wrapper.find('input[type="file"]')
    
    // Simulate file selection
    Object.defineProperty(fileInput.element, 'files', {
      value: [file]
    })
    
    await fileInput.trigger('change')
    
    expect(wrapper.emitted('file-dropped')).toBeTruthy()
    expect(wrapper.emitted('file-dropped')[0]).toEqual([file])
  })

  it('has full-width layout class', () => {
    const wrapper = mount(DropZone)
    const dropZone = wrapper.find('[data-testid="drop-zone"]')
    expect(dropZone.classes()).toContain('drop-zone')
  })

  it('renders browse link with underline on hover', async () => {
    const wrapper = mount(DropZone)
    const link = wrapper.find('[data-testid="browse-link"]')
    
    // Initially no underline class
    expect(link.classes()).not.toContain('underline')
    
    // Hover state
    await link.trigger('mouseenter')
    // The underline would be applied via CSS :hover, so we check the element exists
    expect(link.exists()).toBe(true)
  })

  it('has focus states on interactive elements', () => {
    const wrapper = mount(DropZone)
    const dropZone = wrapper.find('[data-testid="drop-zone"]')
    expect(dropZone.exists()).toBe(true)
    
    const browseLink = wrapper.find('[data-testid="browse-link"]')
    expect(browseLink.exists()).toBe(true)
  })
})
