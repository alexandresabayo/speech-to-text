import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import App from './App.vue'

describe('App', () => {
  it('renders DropZone component', () => {
    const wrapper = mount(App)
    expect(wrapper.find('[data-testid="drop-zone"]').exists()).toBe(true)
  })
})
