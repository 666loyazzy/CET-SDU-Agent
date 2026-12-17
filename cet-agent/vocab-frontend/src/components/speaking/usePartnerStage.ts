import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue'
import { motionAllowed } from '@/composables/studyMotion'
import { LipSync } from '@/live2d/lipSync'
import type { ExpressionIntent } from '@/live2d/expressions'
import type { MotionState } from '@/live2d/interactionMotion'

interface Rig<P> {
  draw(pose: P): void
  dispose(): void
}
interface Actor<P> {
  state: MotionState
  setState(value: MotionState): void
  neutral(): void
  express(intent: ExpressionIntent): void
  greet(): void
  update(now: number, dt: number, animated: boolean, analyser?: AnalyserNode): P
}

// A single render loop and audio context belong to the currently mounted character.
export function usePartnerStage<P>(
  name: string, actor: Actor<P>, canvas: Ref<HTMLCanvasElement | undefined>,
  load: () => Promise<(element: HTMLCanvasElement) => Rig<P>>,
  emit: { (e: 'ready'): void; (e: 'failed', message: string): void }
) {
  const ready = ref(false)
  const error = ref('')
  let rig: Rig<P> | undefined
  let audio: LipSync | undefined
  let frame = 0
  let last = 0
  let disposed = false
  let playId = 0
  function draw(now: number) {
    if (disposed || !rig) return
    frame = requestAnimationFrame(draw)
    const dt = Math.min((now - last) / 1000, .09)
    if (last && dt < (actor.state === 'idle' ? .031 : .016)) return
    last = now
    rig.draw(actor.update(now, dt, motionAllowed.value, audio?.analyser))
  }
  onMounted(async () => {
    try {
      const create = await load()
      if (disposed || !canvas.value) return
      rig = create(canvas.value)
      draw(performance.now())
      ready.value = true
      emit('ready')
    } catch {
      if (disposed) return
      cancelAnimationFrame(frame)
      error.value = name + '加载失败，请重新选择该角色或检查浏览器的图形加速。'
      emit('failed', error.value)
    }
  })
  function stopSpeech() {
    playId++
    audio?.stop()
    actor.setState('idle')
    actor.neutral()
  }
  async function speak(buffer: ArrayBuffer) {
    const id = ++playId
    audio ??= new LipSync(new AudioContext())
    if (audio.audio.state === 'suspended') await audio.audio.resume()
    if (disposed || id !== playId) return
    actor.setState('speaking')
    try { await audio.playFromArrayBuffer(buffer) }
    finally { if (id === playId) actor.setState('idle') }
  }
  function greet() {
    if (motionAllowed.value) actor.greet()
  }
  onBeforeUnmount(() => {
    disposed = true
    cancelAnimationFrame(frame)
    stopSpeech()
    void audio?.audio.close().catch(() => {})
    rig?.dispose()
  })
  return { ready, error, greet, controls: {
    setState: (value: MotionState) => actor.setState(value),
    applyExpressionIntent: (intent: ExpressionIntent) => actor.express(intent),
    noteActivity: () => { if (actor.state === 'idle') actor.neutral() },
    triggerAttention: greet,
    isReady: () => ready.value,
    speak, stopSpeech,
  } }
}
