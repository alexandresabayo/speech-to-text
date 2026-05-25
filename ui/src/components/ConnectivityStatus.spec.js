import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { mount } from '@vue/test-utils'
import ConnectivityStatus from './ConnectivityStatus.vue'

describe('ConnectivityStatus', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.restoreAllMocks()
    vi.useRealTimers()
  })

  it('shows Connected when health endpoint returns ok', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({ status: 'ok' })
    })

    const wrapper = mount(ConnectivityStatus)
    // Advance timers to resolve the initial fetch promise
    await vi.advanceTimersByTimeAsync(0)

    expect(wrapper.text()).toContain('Connected')
    expect(fetch).toHaveBeenCalledWith('http://localhost:8000/api/health')
  })

  it('retries and shows Connected when API becomes available after initial failure', async () => {
    let callCount = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
      callCount++
      if (callCount === 1) {
        return Promise.reject(new Error('Connection refused'))
      }
      return Promise.resolve({ ok: true, json: async () => ({ status: 'ok' }) })
    })

    const wrapper = mount(ConnectivityStatus)
    expect(wrapper.text()).toContain('Disconnected')

    // First check happens on mount - fails
    await vi.advanceTimersByTimeAsync(0)
    expect(callCount).toBe(1)
    expect(wrapper.text()).toContain('Disconnected')

    // Advance time to trigger retry
    await vi.advanceTimersByTimeAsync(3000)
    expect(callCount).toBe(2)

    // Should now be Connected
    expect(wrapper.text()).toContain('Connected')
  })

  it('stops polling once connected', async () => {
    let callCount = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
      callCount++
      return Promise.resolve({ ok: true, json: async () => ({ status: 'ok' }) })
    })

    const wrapper = mount(ConnectivityStatus)
    await vi.advanceTimersByTimeAsync(0)

    expect(wrapper.text()).toContain('Connected')
    expect(callCount).toBe(1)

    // Advance time - should not trigger additional calls
    await vi.advanceTimersByTimeAsync(3000)
    await vi.advanceTimersByTimeAsync(3000)

    expect(callCount).toBe(1)
  })

  it('cleans up interval on component unmount', async () => {
    let callCount = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
      callCount++
      return Promise.reject(new Error('Not ready'))
    })

    const wrapper = mount(ConnectivityStatus)
    await vi.advanceTimersByTimeAsync(0)
    expect(callCount).toBe(1)

    // Advance time to trigger a retry
    await vi.advanceTimersByTimeAsync(3000)
    expect(callCount).toBe(2)

    // Unmount component
    wrapper.unmount()

    // Advance time - should not trigger additional calls
    await vi.advanceTimersByTimeAsync(3000)
    await vi.advanceTimersByTimeAsync(3000)

    expect(callCount).toBe(2)
  })
})
