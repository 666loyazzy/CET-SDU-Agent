import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { defineComponent, h, ref } from 'vue'
import { Viewer } from '@/live2d/viewer'
import { useLive2dViewer } from '@/composables/useLive2dViewer'

const mocks = vi.hoisted(() => ({ from: vi.fn(), addChild: vi.fn(), destroyApp: vi.fn() }))
vi.mock('pixi.js', () => ({
  Ticker: {},
  Application: class {
    stage = { addChild: mocks.addChild }
    destroy = mocks.destroyApp
  }
}))
vi.mock('pixi-live2d-display-lipsyncpatch/cubism4', () => ({
  Live2DModel: { registerTicker: vi.fn(), from: mocks.from }
}))

describe('Live2D navigation lifecycle', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    window.Live2DCubismCore = {}
  })
  afterEach(() => { vi.restoreAllMocks() })

  it('releases a late model without attaching it to a disposed stage', async () => {
    let resolve!: (model: { destroy: ReturnType<typeof vi.fn> }) => void
    mocks.from.mockReturnValue(new Promise(done => { resolve = done }))
    const viewer = new Viewer()
    const setup = viewer.setup(document.createElement('canvas'), '/models/example.model3.json')
    await flushPromises()
    expect(mocks.from).toHaveBeenCalledOnce()
    viewer.dispose()
    const model = { destroy: vi.fn() }
    resolve(model)
    await expect(setup).resolves.toBeUndefined()
    expect(model.destroy).toHaveBeenCalledOnce()
    expect(mocks.addChild).not.toHaveBeenCalled()
    expect(mocks.destroyApp).toHaveBeenCalledOnce()
    expect(viewer.isReady).toBe(false)
  })

  it('does not create a model if unmounted while the runtime is loading', async () => {
    const viewer = new Viewer()
    const setup = viewer.setup(document.createElement('canvas'), '/models/example.model3.json')
    viewer.dispose()
    await setup
    expect(mocks.from).not.toHaveBeenCalled()
    expect(mocks.destroyApp).not.toHaveBeenCalled()
  })

  it('releases the renderer on model failure, including a failed physics request', async () => {
    mocks.from.mockRejectedValue(new Error('physics HTTP 502'))
    vi.spyOn(console, 'error').mockImplementation(() => {})
    const wrapper = mount(defineComponent({
      setup() {
        const canvas = ref<HTMLCanvasElement | null>(null)
        const { loading, error } = useLive2dViewer(canvas, '/models/example.model3.json')
        return () => h('div', [h('canvas', { ref: canvas }), h('span', loading.value ? 'loading' : (error.value ?? ''))])
      },
    }))
    await flushPromises()
    expect(wrapper.text()).toBe('physics HTTP 502')
    expect(mocks.destroyApp).toHaveBeenCalledOnce()
    wrapper.unmount()
    expect(mocks.destroyApp).toHaveBeenCalledOnce()
  })
})
