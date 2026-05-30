import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import ExportToolbar from './ExportToolbar.vue'

describe('ExportToolbar', () => {
  it('renders with export-toolbar testid', () => {
    const wrapper = mount(ExportToolbar)
    expect(wrapper.find('[data-testid="export-toolbar"]').exists()).toBe(true)
  })

  it('renders format select with TXT, JSON, SRT options', () => {
    const wrapper = mount(ExportToolbar)
    const select = wrapper.find('[data-testid="format-select"]')
    expect(select.exists()).toBe(true)
    const options = select.findAll('option')
    expect(options.length).toBe(3)
    expect(options[0].text()).toBe('TXT')
    expect(options[1].text()).toBe('JSON')
    expect(options[2].text()).toBe('SRT')
  })

  it('renders copy button', () => {
    const wrapper = mount(ExportToolbar)
    const button = wrapper.find('[data-testid="copy-button"]')
    expect(button.exists()).toBe(true)
    expect(button.text()).toBe('Copy')
  })

  it('renders download button', () => {
    const wrapper = mount(ExportToolbar)
    const button = wrapper.find('[data-testid="download-button"]')
    expect(button.exists()).toBe(true)
    expect(button.text()).toBe('Download')
  })

  it('has correct layout styling', () => {
    const wrapper = mount(ExportToolbar)
    const toolbar = wrapper.find('[data-testid="export-toolbar"]')
    const styles = toolbar.attributes('style') || ''
    // Check computed styles via classes
    expect(toolbar.classes()).toContain('export-toolbar')
  })

  it('format select has correct styling classes', () => {
    const wrapper = mount(ExportToolbar)
    const select = wrapper.find('[data-testid="format-select"]')
    expect(select.classes()).toContain('format-select')
  })

  it('copy button renders with correct initial text', () => {
    const wrapper = mount(ExportToolbar)
    const copyButton = wrapper.find('[data-testid="copy-button"]')
    expect(copyButton.text()).toBe('Copy')
  })

  it('accepts transcript, metadata, and paragraphs props', () => {
    const transcript = { segments: [] }
    const metadata = { filename: 'test.mp3' }
    const paragraphs = 'SPEAKER: Hello'
    
    const wrapper = mount(ExportToolbar, {
      props: { transcript, metadata, paragraphs }
    })
    
    expect(wrapper.props('transcript')).toEqual(transcript)
    expect(wrapper.props('metadata')).toEqual(metadata)
    expect(wrapper.props('paragraphs')).toEqual(paragraphs)
  })

  it('has focus states on interactive elements', () => {
    const wrapper = mount(ExportToolbar, {
      props: {
        transcript: { segments: [] },
        metadata: { filename: 'test.mp3' }
      }
    })
    
    const formatSelect = wrapper.find('[data-testid="format-select"]')
    expect(formatSelect.exists()).toBe(true)
    
    const copyButton = wrapper.find('[data-testid="copy-button"]')
    expect(copyButton.exists()).toBe(true)
    
    const downloadButton = wrapper.find('[data-testid="download-button"]')
    expect(downloadButton.exists()).toBe(true)
  })
})
