import type * as PIXI from 'pixi.js'
import type { Cubism4InternalModel, Live2DModel } from 'pixi-live2d-display-lipsyncpatch/cubism4'
import { loadLive2dRuntime } from './runtime'
import { openLocalModel, type LocalModel } from './localModel'
import { LipSync } from './lipSync'
import { InteractionMotion, type MotionState } from './interactionMotion'
import {
  AWAY_EXPRESSIONS,
  normalizeIntent,
  pickExpressionName,
  type ExpressionIntent,
} from './expressions'

// 无输入 30s 进入待机随机表情模式; 每 8s 检查一次, 40% 概率触发, 表情持续 4-6s
const AWAY_THRESHOLD_MS = 30_000
const AWAY_CHECK_INTERVAL_MS = 8_000
const AWAY_TRIGGER_CHANCE = 0.4
const AWAY_EXP_MIN_MS = 4_000
const AWAY_EXP_MAX_MS = 6_000

// listening 触发的固定表情
const LISTENING_EXPRESSION = '前倾'

const MOUTH_PARAM = 'ParamMouthOpenY'

// 星月水母 是物理链条式绑定: ParamAngleX/Y/Z 是物理输出 (脸+耳+发 mesh 都跟着走),
// 真正的用户输入是 ParamAngleX2/X3/X4 (被 25/23/26 个物理设置读取, 是链条最上游).
// 直接写 ParamAngleX 会被下一帧 physics.evaluate 从输入 0 计算的结果覆盖, 而且耳朵/头发
// 的物理输出用不到我们的信号 → 头能转但耳朵不动. 写物理输入让物理自然驱动全链.
//
const LUNA_ANGLES = ['ParamAngleX2', 'ParamAngleX3', 'ParamAngleX4'] as const
const STANDARD_ANGLES = ['ParamAngleX', 'ParamAngleY', 'ParamAngleZ'] as const
const BODY_ANGLE_X = 'ParamBodyAngleX' // 该参数在 physics3 里既是输入也是输出, 保持直接写
const EYE_BALL_X = 'ParamEyeBallX'
const EYE_BALL_Y = 'ParamEyeBallY'
const EYE_L_OPEN = 'ParamEyeLOpen'
const EYE_R_OPEN = 'ParamEyeROpen'
const BREATH = 'ParamBreath'
// 星月水母 用 fase80 参数控制水印显隐 (推到 1 隐藏)
// 是否覆盖每帧: 需要作者授权后再启用. HIDE_WATERMARK=true 时才每帧写
const WATERMARK_PARAM = 'fase80'
const HIDE_WATERMARK = true

// pixi Application + Live2D model 封装
// 眨眼: 模型的 EyeBlink group 自动生效 (Live2D 内置), interaction 只做 procedural 补充
// idle motion: model 自动播放 idle group, interaction 在其之上叠加
//
// 参数写入必须挂在 internalModel 'beforeModelUpdate' 事件, 而不是 PIXI ticker.
// 原因: pixi-live2d-display 的 internalModel.update 内部顺序为
//   motion → saveParameters → expression → eyeBlink → focus → naturalMovements(breath) → physics → beforeModelUpdate → model.update()
// 库自带 breath (updateNaturalMovements) 会把 ParamAngleX ±15° / AngleY ±8° / AngleZ ±10° / BodyAngleX ±4° 覆盖成振幅巨大的正弦.
// PIXI ticker 在 render 前跑, 我们的写入会被 breath 覆盖 → interactionMotion 完全失效.
// 挂 beforeModelUpdate 保证在库自带 breath + physics 之后写, 我们的值实际进入渲染.
export class Viewer {
  public isReady = false
  private _disposed = false
  private _app?: PIXI.Application
  private _model?: Live2DModel
  private _local?: Awaited<ReturnType<typeof openLocalModel>>
  private _lipSync?: LipSync
  private _playId = 0
  private _afterMotionHandler?: () => void
  private _beforeModelHandler?: () => void
  private _lastSampledMotion: {
    yaw: number
    pitch: number
    roll: number
    body: number
    gazeX: number
    gazeY: number
    blink: number
    breath: number
  } | null = null
  private _motion = new InteractionMotion()
  private _state: MotionState = 'idle'
  private _lastMotionTime = 0
  private _motionElapsed = 0
  private _reducedMotion = false
  private _simMouth: { start: number; until: number } | null = null
  private _simTurnAbort: (() => void) | null = null
  private _lastActivityAt = performance.now()
  private _awayTimer?: number
  private _awayApplied = false
  private _awayClearTimer?: number

  public async setup(canvas: HTMLCanvasElement, modelUrl: string | LocalModel) {
    if (this._disposed) return
    const { PIXI, Live2DModel } = await loadLive2dRuntime()
    if (this._disposed) return
    const parent = canvas.parentElement
    const width = parent?.clientWidth || 800
    const height = parent?.clientHeight || 600

    this._app = new PIXI.Application({
      view: canvas,
      width,
      height,
      backgroundAlpha: 0,
      antialias: true,
      resolution: window.devicePixelRatio,
      autoDensity: true,
    })

    const application = this._app
    let model: Live2DModel
    if (typeof modelUrl === 'string') {
      model = await Live2DModel.from(modelUrl, { autoHitTest: false, autoFocus: false })
    } else {
      const local = await openLocalModel(modelUrl, url => PIXI.Texture.removeFromCache(url)?.destroy(true))
      if (this._disposed) {
        local.dispose()
        return
      }
      // Do not release a pending Pixi texture before its load callback resolves.
      // Otherwise the loader never settles and may retain the Cubism core model.
      try {
        model = await new Promise<Live2DModel>((resolve, reject) => {
          const pending: Live2DModel = Live2DModel.fromSync(local.settings, {
            autoUpdate: false,
            autoFocus: false,
            autoHitTest: false,
            onLoad: () => resolve(pending),
            onError: error => {
              reject(error)
              if (pending.internalModel) pending.destroy()
            },
          })
        })
      } catch {
        local.dispose()
        throw new Error('本地角色加载失败，请检查模型版本和纹理文件。')
      }
      if (this._disposed) {
        model.destroy()
        local.dispose()
        return
      }
      this._local = local
    }
    // A route change can dispose the canvas while model textures are still loading.
    if (this._app !== application) {
      model.destroy()
      return
    }
    this._model = model
    const [headYaw, headPitch, headRoll] = this._local ? STANDARD_ANGLES : LUNA_ANGLES
    if (this._local) {
      // InteractionMotion already animates the standard angles and breathing.
      const internal = model.internalModel as Cubism4InternalModel
      internal.breath.setParameters([])
      model.automator.autoUpdate = true
    }
    application.stage.addChild(model)

    this._layout()

    // AudioContext 用户手势后才允许 resume, 先 create 好
    this._lipSync = new LipSync(new AudioContext())

    this._reducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches === true
    this._lastMotionTime = performance.now()

    // 参数写入拆成两个 hook, 因为星月水母的头/身/耳走的是物理链条:
    //   afterMotionUpdate (在 saveParameters + physics.evaluate 之前): 写物理输入
    //     ParamAngleX2/X3/X4/BodyAngleX/Breath. 值被 saveParameters 保留, physics 用它驱动
    //     ParamAngleX/Y/Z (头) + Param165/166 (耳/发) 一起动. 若写在 beforeModelUpdate,
    //     loadParameters 会在帧尾恢复保存的快照, 下一帧 physics 读到 0 输入 → 头/耳都不动.
    //   beforeModelUpdate (physics 之后 model.update 之前): 写不进物理链的最终态
    //     ParamMouthOpenY + ParamEyeBallX/Y + eye open + 水印
    this._afterMotionHandler = () => {
      if (!this._model) return
      const now = performance.now()
      const delta = Math.min((now - this._lastMotionTime) / 1000, 0.1)
      this._lastMotionTime = now
      this._motionElapsed += delta
      const m = this._motion.sample({
        now,
        delta,
        elapsed: this._motionElapsed,
        state: this._state,
        reducedMotion: this._reducedMotion,
      })
      // 深复制到本帧缓存, beforeModelUpdate hook 读同一份, 避免二次采样打乱内部缓动状态
      this._lastSampledMotion = { ...m }
      const core = this._model.internalModel.coreModel as any
      // 写物理输入: physics 会用它算 ParamAngleX (头 mesh) + Param165/166 (耳/发)
      core.setParameterValueById(headYaw, m.yaw)
      core.setParameterValueById(headPitch, m.pitch)
      core.setParameterValueById(headRoll, m.roll)
      core.setParameterValueById(BREATH, m.breath)
      core.setParameterValueById(BODY_ANGLE_X, m.body)
    }
    this._beforeModelHandler = () => {
      if (!this._model || !this._lipSync) return
      const m = this._lastSampledMotion
      const core = this._model.internalModel.coreModel as any
      if (m) {
        core.setParameterValueById(EYE_BALL_X, m.gazeX)
        core.setParameterValueById(EYE_BALL_Y, m.gazeY)
        if (m.blink > 0.001) {
          const lOpen = core.getParameterValueById(EYE_L_OPEN) as number
          const rOpen = core.getParameterValueById(EYE_R_OPEN) as number
          core.setParameterValueById(EYE_L_OPEN, Math.min(lOpen, 1 - m.blink * 0.95))
          core.setParameterValueById(EYE_R_OPEN, Math.min(rOpen, 1 - m.blink * 0.95))
        }
      }
      if (!this._local && HIDE_WATERMARK) core.setParameterValueById(WATERMARK_PARAM, 1.0)
      // 嘴部驱动: sim 时合成波, 否则真 lipSync analyser
      let mouth: number
      const now = performance.now()
      if (this._simMouth && now < this._simMouth.until) {
        const t = (now - this._simMouth.start) / 1000
        const syllable = Math.max(0, Math.sin(t * 4 * Math.PI) * 0.5 + 0.5)
        const wobble = Math.max(0, Math.sin(t * 22) * 0.3 + 0.7)
        mouth = syllable * wobble * 0.8
      } else {
        if (this._simMouth) this._simMouth = null
        mouth = this._lipSync.update().volume
      }
      core.setParameterValueById(MOUTH_PARAM, mouth)
    }
    ;(this._model.internalModel as any).on('afterMotionUpdate', this._afterMotionHandler)
    ;(this._model.internalModel as any).on('beforeModelUpdate', this._beforeModelHandler)

    // 让表情切换有 0.5s 淡入淡出. exp3 文件里没写 FadeInTime/FadeOutTime, 默认 0 → 硬切.
    // Monkey-patch expressionManager: 已存在的 defaultExpression 直接设, 后续 createExpression
    // 返回值也 wrap 一层设 fade
    const expMgr = (this._model.internalModel.motionManager as any).expressionManager
    if (expMgr && !this._local) {
      const applyFade = (exp: any) => {
        if (exp?.setFadeInTime) exp.setFadeInTime(0.5)
        if (exp?.setFadeOutTime) exp.setFadeOutTime(0.5)
      }
      applyFade(expMgr.defaultExpression)
      const origCreate = expMgr.createExpression?.bind(expMgr)
      if (origCreate) {
        expMgr.createExpression = (data: any, definition: any) => {
          const exp = origCreate(data, definition)
          applyFade(exp)
          return exp
        }
      }
    }

    window.addEventListener('resize', this._onResize)
    this._lastActivityAt = performance.now()
    if (!this._local) this._awayTimer = window.setInterval(this._awayTick, AWAY_CHECK_INTERVAL_MS)
    this.isReady = true
  }

  // 半身像构图: 模型放大到屏高的 FRAME_ZOOM 倍, 中心下沉到 FRAME_Y_RATIO
  // → 头部近顶部, 胸部以下裁到画外. 想更大更贴脸就加大 ZOOM, 想上抬就减小 Y_RATIO
  private static readonly FRAME_ZOOM = 2.6
  private static readonly FRAME_Y_RATIO = 1.0

  private _layout() {
    if (!this._app || !this._model) return
    const { width, height } = this._app.screen
    const { width: modelWidth, height: modelHeight } = this._model.internalModel
    const scale = this._local
      ? Math.min(width / modelWidth, height / modelHeight)
      : (height / modelHeight) * Viewer.FRAME_ZOOM
    this._model.scale.set(scale)
    this._model.anchor.set(0.5, 0.5)
    this._model.x = width / 2
    this._model.y = height * (this._local ? 0.5 : Viewer.FRAME_Y_RATIO)
  }

  private _onResize = () => {
    if (!this._app) return
    // PIXI 7 的 app.view 是 ICanvas (抽象), 运行时是 HTMLCanvasElement
    const view = this._app.view as HTMLCanvasElement
    const parent = view.parentElement
    if (!parent) return
    this._app.renderer.resize(parent.clientWidth, parent.clientHeight)
    this._layout()
  }

  public async speak(buffer: ArrayBuffer, onEnded?: () => void) {
    const lipSync = this._lipSync
    if (!lipSync) return
    const id = ++this._playId
    if (lipSync.audio.state === 'suspended') {
      await lipSync.audio.resume()
      if (this._disposed || id !== this._playId) return
    }
    this.setState('speaking')
    try {
      await lipSync.playFromArrayBuffer(buffer, onEnded)
    } finally {
      if (!this._disposed && id === this._playId) this.setState('idle')
    }
  }

  public connectMic(stream: MediaStream) {
    return this._lipSync?.connectMediaStream(stream)
  }

  public stopSpeech() {
    this._playId++
    this._lipSync?.stop()
    this.setState('idle')
    this.clearExpression()
  }

  // Live2D expression: model.expression(name|index). 传 undefined 会随机
  public setExpression(nameOrIndex: string | number | undefined) {
    this._model?.expression(nameOrIndex as any)
  }

  /**
   * 应用一个 LLM 意图 (仿 AAAAGENT 的 ExpressionIntent). intent 未知字段会被归一化,
   * pickExpressionName 挑到具体的 exp3 名 (无匹配则清空表情).
   *
   * 坑: model.expression() 无参数在库里是 setRandomExpression() 不是清空,
   *     所以清空必须走 expressionManager.resetExpression()
   */
  public applyExpressionIntent(intent: ExpressionIntent) {
    if (!this._model) return
    const normalized = normalizeIntent(intent)
    const name = this._local
      ? this.listExpressions().find(value =>
          value.toLowerCase() === normalized.emotion ||
          (normalized.emotion !== 'neutral' && normalizeIntent({ emotion: value }).emotion === normalized.emotion))
      : pickExpressionName(normalized)
    if (name) this._model.expression(name as any)
    else this.clearExpression()
  }

  public clearExpression() {
    const mgr = this._model?.internalModel.motionManager.expressionManager
    mgr?.resetExpression()
  }

  /** 从 model3.json Expressions 数组运行时读出所有 exp3 Name */
  public listExpressions(): string[] {
    const mgr = this._model?.internalModel.motionManager.expressionManager as any
    const defs = mgr?.definitions as { Name?: string; File?: string }[] | undefined
    return defs?.map((d) => d.Name ?? '').filter(Boolean) ?? []
  }

  /** 从 model3.json Motions 各 group 读出所有 (group, index) */
  public listMotions(): { group: string; index: number }[] {
    const defs = (this._model?.internalModel.motionManager as any)?.definitions as
      | Record<string, unknown[] | undefined>
      | undefined
    if (!defs) return []
    const out: { group: string; index: number }[] = []
    for (const [group, arr] of Object.entries(defs)) {
      if (!Array.isArray(arr)) continue
      arr.forEach((_, i) => out.push({ group, index: i }))
    }
    return out
  }

  /** 手动触发一个 motion (pixi-live2d-display 的 model.motion 底层调 startMotion) */
  public playMotion(group: string, index = 0) {
    this._model?.motion(group, index)
  }

  /**
   * 端到端模拟一轮对话, 不需要真音频/真 LLM 也能演出全流程:
   * idle → thinking(1s) → speaking(3s, 应用 intent + 合成嘴动) → idle
   * 重复调用会取消前一个 pending 的模拟, 从头开始
   */
  public async simulateTurn(intent: ExpressionIntent = { emotion: 'neutral' }, opts: { thinkMs?: number; speakMs?: number } = {}) {
    const thinkMs = opts.thinkMs ?? 1000
    const speakMs = opts.speakMs ?? 3000
    this._simTurnAbort?.()
    let aborted = false
    this._simTurnAbort = () => { aborted = true }
    const wait = (ms: number) => new Promise<void>((r) => setTimeout(r, ms))

    this.setState('thinking')
    this.applyExpressionIntent({ emotion: 'neutral' })
    await wait(thinkMs)
    if (aborted) return

    this.setState('speaking')
    this.applyExpressionIntent(intent)
    const now = performance.now()
    this._simMouth = { start: now, until: now + speakMs }
    await wait(speakMs)
    if (aborted) return

    this._simMouth = null
    this.applyExpressionIntent({ emotion: 'neutral' })
    this.setState('idle')
    this._simTurnAbort = null
  }

  public setState(state: MotionState) {
    this._state = state
    // 用户开始说话: 无条件 re-apply 前倾, 让每次开麦都有倾听姿态.
    // 之前用 prev !== 'listening' 边缘触发, 但若上次录音失败或状态被别的路径改成
    // listening 又没触发过前倾, 就会漏掉. 幂等 apply 更稳.
    if (state === 'listening' && !this._local) {
      this._model?.expression(LISTENING_EXPRESSION as any)
    }
  }

  public getState(): MotionState {
    return this._state
  }

  /** 有任何用户交互时调用, 重置 30s away 计时并清掉当前的 away 表情 */
  public noteActivity() {
    this._lastActivityAt = performance.now()
    if (this._awayApplied) {
      this.clearExpression()
      this._awayApplied = false
      if (this._awayClearTimer !== undefined) {
        clearTimeout(this._awayClearTimer)
        this._awayClearTimer = undefined
      }
    }
  }

  private _awayTick = () => {
    if (this._awayApplied) return // 有个 away 表情正在展示, 不叠加
    if (performance.now() - this._lastActivityAt < AWAY_THRESHOLD_MS) return
    if (Math.random() >= AWAY_TRIGGER_CHANCE) return
    const name = AWAY_EXPRESSIONS[Math.floor(Math.random() * AWAY_EXPRESSIONS.length)]
    this._model?.expression(name as any)
    this._awayApplied = true
    const duration = AWAY_EXP_MIN_MS + Math.random() * (AWAY_EXP_MAX_MS - AWAY_EXP_MIN_MS)
    this._awayClearTimer = window.setTimeout(() => {
      if (this._awayApplied) {
        this.clearExpression()
        this._awayApplied = false
      }
      this._awayClearTimer = undefined
    }, duration)
  }

  // 点击 / 被叫时触发一次"注意到了"的头部一沉 + 轻微闭眼, 900ms 内自然回中
  public triggerAttention() {
    this._motion.triggerAttention(performance.now())
  }

  public dispose() {
    this._disposed = true
    this._simTurnAbort?.()
    this._simTurnAbort = null
    this._simMouth = null
    if (this._awayTimer !== undefined) {
      clearInterval(this._awayTimer)
      this._awayTimer = undefined
    }
    if (this._awayClearTimer !== undefined) {
      clearTimeout(this._awayClearTimer)
      this._awayClearTimer = undefined
    }
    if (this._model) {
      const im = this._model.internalModel as any
      if (this._afterMotionHandler) im.off('afterMotionUpdate', this._afterMotionHandler)
      if (this._beforeModelHandler) im.off('beforeModelUpdate', this._beforeModelHandler)
    }
    this._afterMotionHandler = undefined
    this._beforeModelHandler = undefined
    this._lastSampledMotion = null
    window.removeEventListener('resize', this._onResize)
    this._model?.destroy()
    this._local?.dispose()
    this._local = undefined
    this._app?.destroy(false, { children: true, texture: false, baseTexture: false })
    this._lipSync?.stop()
    this._lipSync?.audio.close().catch(() => {})
    this._model = undefined
    this._app = undefined
    this._lipSync = undefined
    this._motion.release()
    this.isReady = false
  }
}
