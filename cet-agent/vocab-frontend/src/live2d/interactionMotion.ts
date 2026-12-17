// Adapted from AAAAGENT (github.com/phoiex/AAAAGENT) `desktop/interaction-motion.mjs`
// under its non-commercial license. Rewritten in TS, work-focus state removed,
// attention tap kept as explicit API for click / call-in feedback.
//
// 纯语义时序: 根据对话状态给 head/body/gaze/blink target, 指数缓动到当前值.
// 参数 ID (ParamAngleX 等) 由 viewer 层负责写入 core model, 这个类只输出数字.

export type MotionState = 'idle' | 'listening' | 'thinking' | 'speaking'

export interface MotionValues {
  yaw: number
  pitch: number
  roll: number
  body: number
  gazeX: number
  gazeY: number
  blink: number
  breath: number
}

export interface SampleInput {
  now: number
  delta: number
  elapsed: number
  state: MotionState
  reducedMotion?: boolean
}

const smooth = (t: number): number => t * t * (3 - 2 * t)

const curve = (t: number, points: readonly [number, number][]): number => {
  for (let i = 1; i < points.length; i++) {
    const [end, value] = points[i]
    const [start, previous] = points[i - 1]
    if (t <= end) return previous + (value - previous) * smooth(Math.max(0, (t - start) / (end - start)))
  }
  return points[points.length - 1][1]
}

export class InteractionMotion {
  public values: MotionValues = { yaw: 0, pitch: 0, roll: 0, body: 0, gazeX: 0, gazeY: 0, blink: 0, breath: 0 }
  private attentionAt: number | null = null

  public triggerAttention(now: number): void {
    this.attentionAt = now
  }

  public release(): void {
    this.attentionAt = null
  }

  public sample({ now, delta, elapsed, state, reducedMotion = false }: SampleInput): MotionValues {
    const age = this.attentionAt === null ? Infinity : Math.max(0, (now - this.attentionAt) / 1000)
    if (age > 0.9) this.attentionAt = null

    // tap: 被点/被叫时头部先一沉再回弹, 快速表达"注意到了"
    const tap = age <= 0.9 ? curve(age, [[0, 0], [0.12, -1], [0.32, 0.42], [0.7, 0], [0.9, 0]]) : 0
    // eye: 触发瞬间轻微闭一下眼 (like a startle)
    const eye = age <= 0.4 ? curve(age, [[0, 0], [0.09, 1], [0.16, 1], [0.35, 0], [0.4, 0]]) : 0

    const speaking = state === 'speaking'
    const thinking = state === 'thinking'
    const listening = state === 'listening'

    // breath: 4s 一周期低频正弦, 说话时略快. 范围 0-1 直接喂 ParamBreath
    // 说明: 有 Idle motion 的模型这个会被覆盖没关系; 14酱 这类无 Idle 的模型靠这个"活起来"
    const breathPeriod = speaking ? 2.6 : thinking ? 4.5 : 4.0
    const breath = 0.5 + Math.sin((elapsed / breathPeriod) * Math.PI * 2) * 0.5

    // 全 state 共用一套 base sway; state 只调 offset 和幅度倍率, 不换 sin 公式.
    // 这样 speaking → idle 转场只是幅度衰减, 头/身相位连续, 不会经过 "回到中心" 那个突兀点
    const baseYaw = Math.sin(elapsed * 0.7) * 5.5 + Math.sin(elapsed * 0.24) * 2
    const baseRoll = Math.sin(elapsed * 1.0) * 2.5 + Math.sin(elapsed * 0.36) * 1
    const baseBody = Math.sin(elapsed * 0.7 + 0.4) * 4 + Math.sin(elapsed * 0.22) * 1.5
    const basePitch = Math.sin(elapsed * 1.2) * 1.8
    // 注: 以前有个 earJitter (1.9 Hz sin*0.45) 用来"骗" physics 放大给耳朵抖. 现在头
    // 走的是 ParamAngleX2 物理输入, 物理链自然把慢速头动放大成耳朵/头发的自然摆动,
    // 高频细颤反而落进物理第二关节 (acceleration=10) 的响应带引发共振 → 头看着卡. 摘掉

    // state 各自的偏移和幅度倍率
    const speakScale = speaking ? 1.4 : 1.0
    const rollScale = speaking ? 1.7 : 1.0
    const offYaw = thinking ? 4 : 0
    const offPitch = thinking ? -4 : listening ? 3 : 0
    const offRoll = thinking ? -7 : 0

    const target: MotionValues = {
      yaw: offYaw + baseYaw * speakScale + tap * 0,
      pitch: offPitch + basePitch + tap * 12,
      roll: offRoll + baseRoll * rollScale + tap * 2,
      body: baseBody * speakScale + tap * 1.8,
      gazeX: thinking ? 0.3 + Math.sin(elapsed * 0.4) * 0.035 : 0,
      gazeY: thinking ? 0.18 : age < 0.9 ? 0.1 : 0,
      blink: eye,
      breath,
    }

    if (reducedMotion) {
      // prefers-reduced-motion: 保留状态区分但抹平周期振荡
      target.yaw = thinking ? 4 : 0
      target.pitch = thinking ? -4 : listening ? 3 : 0
      target.roll = thinking ? -7 : 0
      target.body = 0
      target.breath = 0.5
    }

    // 指数缓动. tau 决定响应速度; tap 期间用短 tau, 平时用长 tau 让运动更柔
    const alpha = (tau: number): number => 1 - Math.exp(-Math.max(0, delta) / tau)
    const headTau = age < 0.9 ? 0.055 : 0.22
    const blinkTau = 0.035

    ;(Object.keys(target) as (keyof MotionValues)[]).forEach((key) => {
      const tau = key === 'blink' ? blinkTau : headTau
      this.values[key] += (target[key] - this.values[key]) * alpha(tau)
    })

    return this.values
  }
}
