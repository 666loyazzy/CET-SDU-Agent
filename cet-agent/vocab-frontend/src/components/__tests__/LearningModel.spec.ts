import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { Group } from 'three'
import LearningModel from '../LearningModel.vue'
import { disposeModel, stationIdFor } from '../learningModelResources'

const gpu = vi.hoisted(() => ({
  render: vi.fn(), dispose: vi.fn(), loseContext: vi.fn(), environmentDispose: vi.fn(),
  update: vi.fn(), stop: vi.fn(), uncache: vi.fn(), setTime: vi.fn(), parse: vi.fn(),
}))
// Test the component's scheduler and ownership with a GPU-free renderer.
vi.mock('three', () => {
  class Vector {
    x = 0; y = 0; z = 0
    set(x: number, y: number, z: number) { this.x = x; this.y = y; this.z = z; return this }
    setScalar(n: number) { return this.set(n, n, n) }
    sub() { return this }
  }
  class Node {
    parent: Node | null = null; children: Node[] = []; userData = {}; name = ''
    position = new Vector(); rotation = new Vector(); scale = new Vector().setScalar(1)
    add(child: Node) { child.parent?.remove(child); this.children.push(child); child.parent = this }
    remove(child: Node) { this.children = this.children.filter(node => node !== child) }
    traverse(visit: (node: Node) => void) { visit(this); this.children.forEach(child => child.traverse(visit)) }
    updateMatrixWorld() {}
  }
  return {
    Group: Node, Scene: Node, HemisphereLight: Node, DirectionalLight: Node, Vector3: Vector,
    Box3: class { setFromObject() { return this }; getSize() { return new Vector().setScalar(4) }; getCenter() { return new Vector() } },
    PerspectiveCamera: class extends Node { aspect = 1; lookAt() {}; updateProjectionMatrix() {} },
    WebGLRenderer: class { render = gpu.render; dispose = gpu.dispose; forceContextLoss = gpu.loseContext; setPixelRatio() {}; setSize() {} },
    PMREMGenerator: class { fromScene() { return { texture: {}, dispose: gpu.environmentDispose } }; dispose() {} },
    AnimationMixer: class { update = gpu.update; stopAllAction = gpu.stop; uncacheRoot = gpu.uncache; setTime = gpu.setTime; clipAction() { return { play() {} } } },
    ACESFilmicToneMapping: 4,
  }
})
vi.mock('three/addons/loaders/GLTFLoader.js', () => ({ GLTFLoader: class { parseAsync = gpu.parse } }))
vi.mock('three/addons/environments/RoomEnvironment.js', () => ({ RoomEnvironment: class { dispose() {} } }))

let wrapper: VueWrapper | undefined
let observer: (entries: { isIntersecting: boolean }[]) => void
let changeMotion: () => void
let frames: Map<number, FrameRequestCallback>
let now: number
let model: Group
let media: { matches: boolean; addEventListener: (event: string, callback: () => void) => void; removeEventListener: ReturnType<typeof vi.fn> }
const disconnectSize = vi.fn(), disconnectVisibility = vi.fn()
function paint() {
  now += 40
  const pending = [...frames.values()]
  frames.clear()
  pending.forEach(callback => callback(now))
}
async function show() {
  wrapper = mount(LearningModel, { props: { model: 'learning-desk', alt: '六本学习书' } })
  observer([{ isIntersecting: true }])
  await flushPromises()
  paint()
}
beforeEach(() => {
  vi.clearAllMocks()
  let frameId = 0
  now = 0; frames = new Map()
  model = new Group()
  gpu.parse.mockResolvedValue({ scene: model, animations: [{}] })
  media = { matches: false, addEventListener: vi.fn((_event: string, callback: () => void) => { changeMotion = callback }), removeEventListener: vi.fn() }
  vi.stubGlobal('matchMedia', () => media)
  vi.stubGlobal('WebGL2RenderingContext', class {})
  vi.stubGlobal('ResizeObserver', class { observe() {}; disconnect = disconnectSize })
  vi.stubGlobal('IntersectionObserver', class { constructor(callback: typeof observer) { observer = callback }; observe() {}; disconnect = disconnectVisibility })
  vi.stubGlobal('requestAnimationFrame', (callback: FrameRequestCallback) => { frames.set(++frameId, callback); return frameId })
  vi.stubGlobal('cancelAnimationFrame', (id: number) => frames.delete(id))
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, arrayBuffer: async () => new ArrayBuffer(0) }))
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({} as WebGL2RenderingContext)
  vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue({ width: 480, height: 380 } as DOMRect)
})
afterEach(() => { wrapper?.unmount(); wrapper = undefined; vi.restoreAllMocks(); vi.unstubAllGlobals() })

describe('learning model lifecycle', () => {
  it('updates real book-cover materials from supplied mastery levels without an inactive animation loop', async () => {
    const station = new Group()
    station.userData.station_id = 'vocabulary'
    const material = { name: 'Mastery cover 01', isMeshStandardMaterial: true, color: { setRGB: vi.fn() }, emissive: { setRGB: vi.fn() }, emissiveIntensity: 0, dispose: vi.fn() }
    Object.assign(station, { material })
    model.add(station)
    wrapper = mount(LearningModel, { props: { model: 'vocabulary-shelf', alt: '词汇积累书架', active: false, stationLevels: [.5, 0, 0, 0, 0, 0] } })
    observer([{ isIntersecting: true }])
    await flushPromises(); paint()
    expect(material.color.setRGB).toHaveBeenLastCalledWith(.52 - .46 * .5, .64 - .40 * .5, .82 - .25 * .5)
    expect(material.emissiveIntensity).toBe(.19)
    await wrapper.setProps({ stationLevels: [1, 0, 0, 0, 0, 0] })
    paint()
    expect(material.emissiveIntensity).toBe(.38)
    expect(frames.size).toBe(0)
    wrapper.unmount(); wrapper = undefined
    expect(material.dispose).toHaveBeenCalledOnce()
  })

  it('keeps an inactive microphone static and starts/stops animation when active changes', async () => {
    wrapper = mount(LearningModel, { props: { model: 'recording-microphone', alt: '银色录音麦克风', active: false } })
    expect(wrapper.find('img').attributes('src')).toBe(`${import.meta.env.BASE_URL}illustrations/lab/recording-microphone.png`)
    observer([{ isIntersecting: true }])
    await flushPromises()
    paint()
    expect(fetch).toHaveBeenCalledWith(`${import.meta.env.BASE_URL}illustrations/lab/recording-microphone.glb`, expect.any(Object))
    expect(gpu.update).not.toHaveBeenCalled()
    expect(frames.size).toBe(0)
    expect(wrapper.find('button').exists()).toBe(false)
    await wrapper.setProps({ active: true })
    paint(); paint()
    expect(gpu.update).toHaveBeenLastCalledWith(.04)
    expect(frames.size).toBe(1)
    const updates = gpu.update.mock.calls.length
    await wrapper.setProps({ active: false })
    paint()
    observer([{ isIntersecting: false }])
    observer([{ isIntersecting: true }])
    paint()
    expect(gpu.update).toHaveBeenCalledTimes(updates)
    expect(frames.size).toBe(0)
  })

  it('loads only in view, pauses offscreen and on demand, then releases the renderer', async () => {
    wrapper = mount(LearningModel, { props: { model: 'learning-desk', alt: '六本学习书' } })
    expect(fetch).not.toHaveBeenCalled()
    observer([{ isIntersecting: true }])
    await flushPromises()
    expect(wrapper.emitted('ready')).toEqual([[true]])
    paint(); paint()
    expect(gpu.update).toHaveBeenLastCalledWith(.04)
    expect(frames.size).toBe(1)
    observer([{ isIntersecting: false }])
    expect(frames.size).toBe(0)
    observer([{ isIntersecting: true }])
    await wrapper.find('button').trigger('click')
    paint()
    expect(frames.size).toBe(0)
    expect(wrapper.find('button').attributes('aria-label')).toBe('播放动画')
    wrapper.unmount(); wrapper = undefined
    expect(gpu.stop).toHaveBeenCalledOnce()
    expect(gpu.uncache).toHaveBeenCalledWith(model)
    expect(gpu.dispose).toHaveBeenCalledOnce()
    expect(gpu.loseContext).toHaveBeenCalledOnce()
    expect(gpu.environmentDispose).toHaveBeenCalledOnce()
    expect(disconnectSize).toHaveBeenCalledOnce()
    expect(disconnectVisibility).toHaveBeenCalledOnce()
    expect(media.removeEventListener).toHaveBeenCalledWith('change', changeMotion)
    expect(frames.size).toBe(0)
  })

  it('renders reduced motion once and reacts to changed motion and tab visibility preferences', async () => {
    media.matches = true
    await show()
    expect(gpu.setTime).toHaveBeenCalledWith(0)
    expect(gpu.update).not.toHaveBeenCalled()
    expect(frames.size).toBe(0)
    expect(wrapper!.find('button').exists()).toBe(false)
    media.matches = false; changeMotion(); paint()
    expect(frames.size).toBe(1)
    vi.spyOn(document, 'hidden', 'get').mockReturnValue(true)
    document.dispatchEvent(new Event('visibilitychange'))
    expect(frames.size).toBe(0)
  })

  it('keeps an accessible poster when loading fails without leaving animation work', async () => {
    vi.mocked(fetch).mockRejectedValueOnce(new Error('offline'))
    await show()
    expect(wrapper!.find('img').attributes('alt')).toBe('六本学习书')
    expect(wrapper!.emitted('ready')).toEqual([[false]])
    expect(frames.size).toBe(0)
    expect(gpu.render).not.toHaveBeenCalled()
  })

  it('disposes a model that finishes parsing after unmount and aborts the pending request', async () => {
    let resolve!: (value: unknown) => void
    gpu.parse.mockReturnValueOnce(new Promise(done => { resolve = done }))
    await show()
    const geometry = { dispose: vi.fn() }
    Object.assign(model, { geometry })
    const signal = vi.mocked(fetch).mock.calls[0][1]!.signal!
    wrapper!.unmount(); wrapper = undefined
    expect(signal.aborted).toBe(true)
    resolve({ scene: model, animations: [] })
    await flushPromises()
    expect(geometry.dispose).toHaveBeenCalledOnce()
    expect(gpu.render).not.toHaveBeenCalled()
    expect(frames.size).toBe(0)
  })
})

describe('model picking and resource ownership', () => {
  it('finds a known station through an emblem mesh and ignores unknown metadata', () => {
    const station = new Group(), cover = new Group(), emblem = new Group()
    station.userData.station_id = 'writing'
    station.add(cover); cover.add(emblem)
    expect(stationIdFor(emblem)).toBe('writing')
    station.userData.station_id = 'unknown'
    expect(stationIdFor(emblem)).toBeUndefined()
  })

  it('disposes shared geometry, materials and textures exactly once', () => {
    const geometry = { dispose: vi.fn() }, texture = { isTexture: true, dispose: vi.fn() }
    const material = { map: texture, roughnessMap: texture, dispose: vi.fn() }
    const second = new Group()
    Object.assign(model, { geometry, material })
    Object.assign(second, { geometry, material: [material] })
    model.add(second)
    disposeModel(model)
    expect(geometry.dispose).toHaveBeenCalledOnce()
    expect(material.dispose).toHaveBeenCalledOnce()
    expect(texture.dispose).toHaveBeenCalledOnce()
  })
})
