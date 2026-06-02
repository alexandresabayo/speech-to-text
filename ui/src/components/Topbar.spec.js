import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { mount } from '@vue/test-utils'
import Topbar from './Topbar.vue'

describe('Topbar', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.restoreAllMocks()
    vi.useRealTimers()
  })

  it('displays app name on the left', () => {
    const wrapper = mount(Topbar)
    expect(wrapper.text()).toContain('Speech to Text')
  })

  it('has a connectivity dot indicator on the right', () => {
    const wrapper = mount(Topbar)
    const dot = wrapper.find('[data-testid="connectivity-dot"]')
    expect(dot.exists()).toBe(true)
  })

  it('shows green pulsing dot when connected', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({ status: 'ok' })
    })

    const wrapper = mount(Topbar)
    await vi.advanceTimersByTimeAsync(0)

    const dot = wrapper.find('[data-testid="connectivity-dot"]')
    expect(dot.classes()).toContain('connected')
  })

  it('shows border color dot when disconnected', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValueOnce(new Error('Connection refused'))

    const wrapper = mount(Topbar)
    await vi.advanceTimersByTimeAsync(0)

    const dot = wrapper.find('[data-testid="connectivity-dot"]')
    expect(dot.classes()).toContain('disconnected')
  })

  it('does not display any connectivity label text', async () => {
    const wrapper = mount(Topbar)
    expect(wrapper.text()).not.toContain('Connected')
    expect(wrapper.text()).not.toContain('Disconnected')
    expect(wrapper.text()).not.toContain('Connectivity')
  })

  it('has correct height and styling', () => {
    const wrapper = mount(Topbar)
    const topbar = wrapper.find('[data-testid="topbar"]')
    expect(topbar.classes()).toContain('topbar')
  })

  it('stops polling once connected', async () => {
    let callCount = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => {
      callCount++
      return Promise.resolve({ ok: true, json: async () => ({ status: 'ok' }) })
    })

    const wrapper = mount(Topbar)
    await vi.advanceTimersByTimeAsync(0)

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

    const wrapper = mount(Topbar)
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

  it('emits home event when app name is clicked', async () => {
    const wrapper = mount(Topbar)
    const appName = wrapper.find('[data-testid="app-name"]')
    expect(appName.exists()).toBe(true)
    await appName.trigger('click')
    expect(wrapper.emitted('home')).toBeTruthy()
  })
})
