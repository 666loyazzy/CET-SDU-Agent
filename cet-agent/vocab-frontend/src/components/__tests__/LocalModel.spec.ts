import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import Live2dCanvas from '@/components/Live2dCanvas.vue'
import { openLocalModel, readLocalModel } from '@/live2d/localModel'

const mock = vi.hoisted(() => ({
  fromSync: vi.fn(),
  release: vi.fn(),
  hasMocConsistency: vi.fn(() => 1),
  createURL: vi.fn((file: File) => 'blob:' + file.name),
  revokeURL: vi.fn(),
}))
vi.mock('pixi.js', () => ({
  Ticker: {},
  Texture: { removeFromCache: mock.release },
  Application: class {
    screen = { width: 960, height: 600 }
    stage = { addChild: vi.fn() }
    destroy = vi.fn()
  },
}))
vi.mock('pixi-live2d-display-lipsyncpatch/cubism4', () => ({
  cubism4Ready: vi.fn(),
  Cubism4ModelSettings: class {},
  Live2DModel: { registerTicker: vi.fn(), fromSync: mock.fromSync },
}))

function file(path: string, contents = '{}') {
  const result = new File([contents], path.split('/').pop()!)
  Object.defineProperty(result, 'webkitRelativePath', { value: '模型/导出/' + path })
  return result
}

function files(extra = {}) {
  const FileReferences = { Moc: 'test.moc3', Textures: ['./纹理/一.png'], ...extra }
  return [
    file('测试.model3.json', JSON.stringify({ Version: 3, FileReferences })),
    file('test.moc3', 'MOC3'),
    file('纹理/一.png'),
  ]
}

describe('local character folder', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.stubGlobal('Live2DCubismCore', { Moc: { prototype: { hasMocConsistency: mock.hasMocConsistency } } })
    vi.stubGlobal('URL', class extends URL {
      static createObjectURL = mock.createURL
      static revokeObjectURL = mock.revokeURL
    })
    vi.stubGlobal('AudioContext', class {
      createAnalyser() { return { getFloatTimeDomainData: vi.fn() } }
      close = vi.fn().mockResolvedValue(undefined)
    })
  })
  afterEach(() => {
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  it('keeps only referenced assets and restricts every lazy lookup to local files', async () => {
    const input = files({
      Physics: '姿态.json',
      Expressions: [{ Name: 'Happy', File: '表情.json' }],
      Motions: { Idle: [{ File: '待机.json', Sound: 'a.wav' }] },
    })
    const model = await readLocalModel([
      ...input, file('姿态.json'), file('表情.json'), file('待机.json'), file('a.wav'), file('private.txt'),
    ])
    expect(model.name).toBe('测试')
    expect(model.resources.has('private.txt')).toBe(false)
    expect(model.manifest.FileReferences.Motions?.Idle?.[0]?.Sound).toBeUndefined()
    expect(mock.createURL).not.toHaveBeenCalled()
    const scope = await openLocalModel(model, mock.release)
    expect(scope.settings.resolveURL('./纹理/一.png')).toBe('blob:一.png')
    expect(scope.settings.resolveURL('./纹理/一.png')).toBe('blob:一.png')
    expect(scope.settings.resolveURL('表情.json')).toBe('blob:表情.json')
    expect(() => scope.settings.resolveURL('https://example.org/test.png')).toThrow()
    expect(mock.createURL).toHaveBeenCalledTimes(2)
    scope.dispose()
    scope.dispose()
    expect(mock.revokeURL).toHaveBeenCalledTimes(2)
    expect(mock.release).toHaveBeenCalledWith('blob:一.png')
    expect(() => scope.settings.resolveURL('待机.json')).toThrow()
    const remounted = await openLocalModel(model, mock.release)
    expect(remounted.settings.resolveURL('待机.json')).toBe('blob:待机.json')
    remounted.dispose()
  })

  it.each([
    { Moc: 'https://example.org/test.moc3' },
    { Textures: ['//example.org/photo.png'] },
    { Textures: ['../photo.png'] },
    { Pose: 'file:///avatar.json' },
    { DisplayInfo: '%2e%2e/title.json' },
    { UserData: '/meta.json' },
    { Physics: 'missing.json' },
    { Expressions: [{ Name: 'happy', File: 'data:text/plain,x.json' }] },
    { Motions: { Idle: [{ File: '测试.model3.json', Sound: '//example.org/sound.mp3' }] } },
  ])('rejects external, missing or out-of-folder references %j', async resources => {
    await expect(readLocalModel(files(resources))).rejects.toThrow()
    expect(mock.createURL).not.toHaveBeenCalled()
  })

  it('rejects ambiguous manifests, oversized imports and broken moc data', async () => {
    await expect(readLocalModel([])).rejects.toThrow('.model3.json')
    await expect(readLocalModel([...files(), file('also.model3.json')])).rejects.toThrow('.model3.json')
    const oversized = files()
    Object.defineProperty(oversized[2], 'size', { value: 128 * 1024 * 1024 })
    await expect(readLocalModel(oversized)).rejects.toThrow('128 MB')
    const bad = files()
    bad[1] = file('test.moc3', 'bad')
    await expect(readLocalModel(bad)).rejects.toThrow('.moc3')
    mock.hasMocConsistency.mockReturnValueOnce(0)
    await expect(openLocalModel(await readLocalModel(files()), mock.release)).rejects.toThrow('损坏')
    expect(mock.createURL).not.toHaveBeenCalled()
  })

  it('emits ready, drives standard motion and releases private resources on unmount', async () => {
    const handlers = new Map<string, () => void>()
    const set = vi.fn()
    const model = {
      destroy: vi.fn(),
      automator: { autoUpdate: false },
      internalModel: {
        width: 360, height: 720,
        on: (key: string, fn: () => void) => handlers.set(key, fn),
        off: (key: string) => handlers.delete(key),
        coreModel: { setParameterValueById: set },
        motionManager: {},
        breath: { setParameters: vi.fn() },
      },
      scale: { set: vi.fn() },
      anchor: { set: vi.fn() },
      expression: vi.fn(),
    }
    mock.fromSync.mockImplementationOnce((settings, options) => {
      settings.resolveURL('test.moc3')
      settings.resolveURL('./纹理/一.png')
      queueMicrotask(options.onLoad)
      return model
    })
    const wrapper = mount(Live2dCanvas, { props: { modelUrl: await readLocalModel(files()) } })
    await vi.waitFor(() => expect(wrapper.emitted('ready')).toHaveLength(1))
    expect(wrapper.vm.isReady()).toBe(true)
    expect(model.automator.autoUpdate).toBe(true)
    wrapper.vm.setState('listening')
    wrapper.vm.applyExpressionIntent({ emotion: 'happy', gesture: 'heart' })
    handlers.get('afterMotionUpdate')!()
    handlers.get('beforeModelUpdate')!()
    const ids = set.mock.calls.map(call => call[0])
    expect(ids).toEqual(expect.arrayContaining(['ParamAngleX', 'ParamAngleY', 'ParamAngleZ', 'ParamMouthOpenY']))
    expect(ids).not.toContain('ParamAngleX2')
    expect(ids).not.toContain('fase80')
    expect(model.expression).not.toHaveBeenCalled()
    wrapper.unmount()
    expect(mock.revokeURL).toHaveBeenCalledTimes(2)
    expect(model.destroy).toHaveBeenCalledOnce()
    expect(handlers.size).toBe(0)
  })

  it('frees a partially loaded model and emits a readable failure', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    const destroy = vi.fn()
    mock.fromSync.mockImplementationOnce((settings, options) => {
      settings.resolveURL('./纹理/一.png')
      queueMicrotask(() => options.onError(new Error('texture failure')))
      return { internalModel: {}, destroy }
    })
    const wrapper = mount(Live2dCanvas, { props: { modelUrl: await readLocalModel(files()) } })
    await vi.waitFor(() => expect(wrapper.emitted('failed')?.[0]?.[0]).toContain('纹理'))
    expect(wrapper.emitted('ready')).toBeUndefined()
    expect(mock.revokeURL).toHaveBeenCalledOnce()
    expect(destroy).toHaveBeenCalledOnce()
    wrapper.unmount()
    expect(mock.revokeURL).toHaveBeenCalledOnce()
  })

  it('releases late private textures without emitting ready after a character switch', async () => {
    const destroy = vi.fn()
    let finish!: () => void
    mock.fromSync.mockImplementationOnce((settings, options) => {
      settings.resolveURL('./纹理/一.png')
      finish = options.onLoad
      return { destroy }
    })
    const wrapper = mount(Live2dCanvas, { props: { modelUrl: await readLocalModel(files()) } })
    await vi.waitFor(() => expect(mock.fromSync).toHaveBeenCalledOnce())
    wrapper.unmount()
    finish()
    await vi.waitFor(() => expect(mock.revokeURL).toHaveBeenCalledOnce())
    expect(destroy).toHaveBeenCalledOnce()
    expect(wrapper.emitted('ready')).toBeUndefined()
    expect(wrapper.emitted('failed')).toBeUndefined()
  })
})
