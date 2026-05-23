import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import ConnectivityStatus from './ConnectivityStatus.vue'

// Mock global fetch
global.fetch = vi.fn()

describe('ConnectivityStatus', () => {
  it('displays "Disconnected" when API is unreachable', async () => {
    fetch.mockResolvedValue({ ok: false })
    
    const wrapper = mount(ConnectivityStatus)
    await new Promise(resolve => setTimeout(resolve, 0)) // allow async
    
    expect(wrapper.text()).toContain('Disconnected')
  })

  it('displays "Connected" when API returns 200', async () => {
    fetch.mockResolvedValue({ ok: true, json: () => Promise.resolve({ status: 'ok' }) })
    
    const wrapper = mount(ConnectivityStatus)
    await new Promise(resolve => setTimeout(resolve, 0)) // allow async
    
    expect(wrapper.text()).toContain('Connected')
  })
})
