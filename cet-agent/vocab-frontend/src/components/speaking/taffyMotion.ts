import { InteractionMotion, type MotionState } from '@/live2d/interactionMotion'
import { normalizeIntent, type ExpressionIntent } from '@/live2d/expressions'

const unit = (x: number) => Math.min(1, Math.max(0, x))
const ease = (x: number) => unit(x) ** 2 * (3 - 2 * unit(x))
const pulse = (age: number, attack: number, hold: number, release: number) =>
  ease(age / attack) * (1 - ease((age - attack - hold) / release))

export interface Pose {
  yaw: number; pitch: number; roll: number; breath: number; sway: number; lean: number
  blink: number; wink: number; gazeX: number; gazeY: number
  smile: number; surprise: number; mouth: number; round: number; hair: number
}

// The earcups follow the skull. Tips of the curls trail it like damped pendulums.
export class TaffyMotion {
  private motion = new InteractionMotion()
  private elapsed = 0
  private nextBlink = 2.4
  private winkAt = -20
  private emotionAt = -20
  private intent = normalizeIntent({ emotion: 'neutral' })
  private hairSpeed = 0
  private priorRoll = 0
  private stateTime = 0
  private wave = new Float32Array(1024)
  private spectrum = new Uint8Array(256)
  state: MotionState = 'idle'
  pose: Pose = {
    yaw: 0, pitch: 0, roll: 0, breath: 0, sway: 0, lean: 0, blink: 0, wink: 0,
    gazeX: 0, gazeY: 0, smile: 0, surprise: 0, mouth: 0, round: 0, hair: 0,
  }

  setState(value: MotionState) {
    if (this.state !== value) this.stateTime = this.elapsed
    this.state = value
    if (value === 'listening') this.neutral()
  }
  neutral() { this.emotionAt = this.winkAt = -20 }
  express(intent: ExpressionIntent) {
    this.intent = normalizeIntent(intent)
    this.emotionAt = this.elapsed
    if (this.intent.emotion === 'happy' || this.intent.gesture === 'heart') this.winkAt = this.elapsed + .5
  }
  greet() {
    this.express({ emotion: 'happy', intensity: 1 })
    this.winkAt = this.elapsed
  }

  update(now: number, dt: number, animated: boolean, analyser?: AnalyserNode) {
    this.elapsed += dt
    const t = this.elapsed
    const p = this.pose
    const m = this.motion.sample({ now, delta: dt, elapsed: t, state: this.state, reducedMotion: !animated })
    const move = (key: keyof Pose, target: number, tau = .17) => {
      p[key] += (target - p[key]) * (1 - Math.exp(-dt / tau))
    }
    const { emotion, gesture, intensity } = this.intent
    const expression = pulse(t - this.emotionAt, .25, 3.1, 1.1) * (.6 + .4 * intensity)
    const delighted = emotion === 'happy' || emotion === 'warm' || gesture === 'heart'
    const sympathetic = emotion === 'sad' || gesture === 'comfort'
    p.smile = expression * (delighted ? 1 : sympathetic ? -.45 : emotion === 'angry' ? -.8 : 0)
    p.surprise = expression * Number(emotion === 'surprised')
    p.wink = animated ? pulse(t - this.winkAt, .095, .14, .16) : 0
    p.blink = animated && !p.wink ? pulse(t - this.nextBlink, .085, .045, .14) : 0
    if (t - this.nextBlink > .27) this.nextBlink = t + 2.3 + Math.random() * 3
    if (p.wink) this.nextBlink = t + 2.4

    // Lip aperture follows measured speech energy. Relative high-frequency power
    // narrows or spreads the lips without pretending to be a phoneme recognizer.
    let volume = 0
    if (analyser && this.state === 'speaking') {
      analyser.getFloatTimeDomainData(this.wave)
      let sum = 0
      for (const x of this.wave) sum += x * x
      volume = unit((Math.sqrt(sum / this.wave.length) - .009) * 7)
      analyser.getByteFrequencyData(this.spectrum)
      let upper = 0, low = 1
      const hz = analyser.context.sampleRate / analyser.fftSize
      for (let i = 2; i < this.spectrum.length; i++) {
        const energy = this.spectrum[i] ** 2
        if (hz * i < 950) low += energy
        else if (hz * i < 4200) upper += energy
      }
      move('round', unit(1.2 - upper / low * 1.3), .05)
    }
    move('mouth', volume, volume > p.mouth ? .028 : .055)
    const age = t - this.stateTime
    const listening = this.state === 'listening'
    const thinking = this.state === 'thinking'
    move('lean', listening ? 1 : gesture === 'lean' ? expression * .7 : 0, .24)
    move('gazeX', thinking ? .72 : animated ? .19 * Math.sin(t * 1.4) + m.yaw * .012 : 0)
    move('gazeY', thinking ? -.56 : listening ? .17 : 0)
    const nod = animated && listening ? pulse(age, .33, .04, .52) : 0
    p.yaw = m.yaw * .52
    p.pitch = m.pitch * .56 + nod * 3 + p.mouth * 1.3 + Number(sympathetic) * expression * 2
    p.roll = m.roll * .66 + 4 * p.lean - 2.5 * p.wink + 1.6 * p.smile
    p.sway = m.body
    p.breath = m.breath - .5
    // Use small integration steps even when returning from a background tab.
    const target = animated ? Math.max(-14, Math.min(14, (p.roll - this.priorRoll) * 1.4 / Math.max(dt, .01))) : 0
    this.priorRoll = p.roll
    for (let left = dt; left > 0; left -= .01) {
      const step = Math.min(.01, left)
      this.hairSpeed += ((target - p.hair) * 66 - this.hairSpeed * 10) * step
      p.hair += this.hairSpeed * step
    }
    return p
  }
}
