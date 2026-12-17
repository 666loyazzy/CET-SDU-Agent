const CORE_URL = `${import.meta.env.BASE_URL}vendor/live2dcubismcore.25ae938cb4fe282c.min.js`
const CORE_TIMEOUT_MS = 20_000

let corePromise: Promise<void> | undefined

export function loadCubismCore(): Promise<void> {
  if (window.Live2DCubismCore) return Promise.resolve()
  if (corePromise) return corePromise

  corePromise = new Promise<void>((resolve, reject) => {
    const script = document.createElement('script')
    script.src = CORE_URL
    script.async = true
    script.dataset.cetLive2dCore = ''
    const finish = (error?: Error) => {
      window.clearTimeout(timeout)
      script.onload = null
      script.onerror = null
      if (error) {
        script.remove()
        reject(error)
      } else {
        resolve()
      }
    }
    const timeout = window.setTimeout(
      () => finish(new Error('角色引擎加载超时，请重新进入口语页面再试。')),
      CORE_TIMEOUT_MS,
    )
    script.onload = () => finish(window.Live2DCubismCore
      ? undefined : new Error('角色引擎未能初始化，请重新进入口语页面再试。'))
    script.onerror = () => finish(new Error('角色引擎加载失败，请检查网络后重新进入口语页面。'))
    document.head.appendChild(script)
  }).catch((error) => {
    corePromise = undefined
    throw error
  })
  return corePromise
}

type Runtime = {
  PIXI: typeof import('pixi.js')
  Live2DModel: typeof import('pixi-live2d-display-lipsyncpatch/cubism4')['Live2DModel']
}

let runtimePromise: Promise<Runtime> | undefined

export function loadLive2dRuntime(): Promise<Runtime> {
  // Pixi can load in parallel, but Cubism's module reads Core during evaluation.
  return runtimePromise ??= Promise.all([
    import('pixi.js'),
    loadCubismCore().then(() => import('pixi-live2d-display-lipsyncpatch/cubism4')),
  ]).then(([PIXI, { Live2DModel }]) => {
    Live2DModel.registerTicker(PIXI.Ticker)
    return { PIXI, Live2DModel }
  }).catch((error) => {
    runtimePromise = undefined
    throw error
  })
}
