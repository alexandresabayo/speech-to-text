import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import App from './App.vue'

describe('App', () => {
  it('renders DropZone component', () => {
    const wrapper = mount(App)
    expect(wrapper.find('[data-testid="drop-zone"]').exists()).toBe(true)
  })

  it('shows processing state when file is dropped', async () => {
    const wrapper = mount(App)
    
    // Mock fetch to return a job_id
    global.fetch = vi.fn(() => 
      Promise.resolve({
        ok: true,
        json: () => Promise.resolve({ job_id: 'test-job-id' })
      })
    )
    
    await wrapper.find('[data-testid="drop-zone"]').trigger('file-dropped', new File([''], 'test.wav', { type: 'audio/wav' }))
    
    // Should show processing state
    expect(wrapper.find('[data-testid="processing-state"]').exists()).toBe(true)
  })
})
