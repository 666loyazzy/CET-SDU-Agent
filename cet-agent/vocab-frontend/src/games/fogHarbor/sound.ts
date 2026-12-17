import { onBeforeUnmount, ref, watch } from 'vue'

const tunes = {
  ok: [523, 659, 784],
  tap: [659],
  win: [392, 523, 659, 784, 1046],
  miss: [294, 220],
  concert: [392, 523, 659, 784, 880, 784, 659, 523, 587, 659, 784, 659, 523, 392, 523]
}

export function useHarborSound() {
  let engine: AudioContext | undefined
  const enabled = ref(true)
  const key = 'cet-fog-harbor-feedback'
  try {
    enabled.value = localStorage.getItem(key) !== 'off'
  } catch {
    /* Session only */
  }

  function stop() {
    void engine?.close().catch(() => {})
    engine = undefined
  }

  function tone(kind: keyof typeof tunes) {
    if (!enabled.value || !window.AudioContext) return
    try {
      const ctx = (engine ??= new AudioContext())
      if (ctx.state === 'suspended') void ctx.resume().catch(() => {})
      const concert = kind === 'concert'
      tunes[kind].forEach((frequency, i) => {
        const start = ctx.currentTime + i * (concert ? 0.185 : 0.092)
        const osc = ctx.createOscillator()
        const envelope = ctx.createGain()
        osc.frequency.value = frequency
        envelope.gain.setValueAtTime(0.001, start)
        envelope.gain.exponentialRampToValueAtTime(0.052, start + 0.012)
        const duration = concert ? 0.54 : 0.2
        envelope.gain.exponentialRampToValueAtTime(0.001, start + duration)
        osc.connect(envelope).connect(ctx.destination)
        osc.start(start)
        osc.stop(start + duration + 0.02)
      })
    } catch {
      /* Audio is optional. */
    }
  }

  watch(enabled, (on) => {
    if (!on) stop()
    else tone('tap')
    try {
      localStorage.setItem(key, on ? 'on' : 'off')
    } catch {
      /* Session only */
    }
  })
  onBeforeUnmount(stop)
  return { enabled, tone, stop }
}
