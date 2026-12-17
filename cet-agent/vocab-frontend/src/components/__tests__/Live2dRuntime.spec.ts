import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({ registerTicker: vi.fn() }))
vi.mock('pixi.js', () => ({ Ticker: {} }))
vi.mock('pixi-live2d-display-lipsyncpatch/cubism4', () => {
  if (!window.Live2DCubismCore) throw new Error('Cubism evaluated before Core')
  return { Live2DModel: { registerTicker: mocks.registerTicker } }
})

const script = () => document.querySelector<HTMLScriptElement>('script[data-cet-live2d-core]')!

describe('Live2D runtime loading', () => {
  beforeEach(() => {
    vi.resetModules()
    vi.clearAllMocks()
    vi.useFakeTimers()
    window.Live2DCubismCore = undefined
    document.head.querySelectorAll('script[data-cet-live2d-core]').forEach(node => node.remove())
  })
  afterEach(() => {
    vi.useRealTimers()
    window.Live2DCubismCore = undefined
  })

  it('shares a single runtime request and waits for Core before evaluating Cubism', async () => {
    const { loadLive2dRuntime } = await import('@/live2d/runtime')
    const first = loadLive2dRuntime()
    expect(loadLive2dRuntime()).toBe(first)
    expect(document.querySelectorAll('script[data-cet-live2d-core]')).toHaveLength(1)
    const source = new URL(script().src)
    expect(source.origin).toBe(window.location.origin)
    expect(source.pathname).toMatch(/\/vendor\/live2dcubismcore\.25ae938cb4fe282c\.min\.js$/)
    expect(mocks.registerTicker).not.toHaveBeenCalled()
    window.Live2DCubismCore = {}
    script().dispatchEvent(new Event('load'))
    const runtime = await first
    expect(mocks.registerTicker).toHaveBeenCalledOnce()
    expect(await loadLive2dRuntime()).toBe(runtime)
    expect(vi.getTimerCount()).toBe(0)
  })

  it('reuses an already loaded Core without injecting another script', async () => {
    window.Live2DCubismCore = {}
    const { loadCubismCore } = await import('@/live2d/runtime')
    await loadCubismCore()
    expect(script()).toBeNull()
    expect(vi.getTimerCount()).toBe(0)
  })

  it.each(['error', 'load'])('clears a failed %s request so a later mount can retry', async event => {
    const { loadLive2dRuntime } = await import('@/live2d/runtime')
    const first = loadLive2dRuntime()
    const rejected = expect(first).rejects.toThrow('角色引擎')
    script().dispatchEvent(new Event(event))
    await rejected
    expect(script()).toBeNull()
    expect(vi.getTimerCount()).toBe(0)
    const retry = loadLive2dRuntime()
    expect(retry).not.toBe(first)
    window.Live2DCubismCore = {}
    script().dispatchEvent(new Event('load'))
    await retry
    expect(mocks.registerTicker).toHaveBeenCalledOnce()
  })

  it('bounds a stalled Core request and removes its script and timer', async () => {
    const { loadCubismCore } = await import('@/live2d/runtime')
    const pending = loadCubismCore()
    const rejected = expect(pending).rejects.toThrow('加载超时')
    await vi.advanceTimersByTimeAsync(20_000)
    await rejected
    expect(script()).toBeNull()
    expect(vi.getTimerCount()).toBe(0)
  })
})
