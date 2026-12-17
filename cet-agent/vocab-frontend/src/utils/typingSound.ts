export type TypingFeedbackKind = 'correct' | 'wrong' | 'complete'

interface Note {
  hertz: number
  offset: number
  duration: number
  volume: number
}

const cues: Record<TypingFeedbackKind, readonly Note[]> = {
  correct: [
    { hertz: 988, offset: 0, duration: 0.093, volume: 0.16 },
    { hertz: 1480, offset: 0.016, duration: 0.065, volume: 0.055 },
  ],
  wrong: [
    { hertz: 294, offset: 0, duration: 0.065, volume: 0.14 },
    { hertz: 196, offset: 0.060, duration: 0.112, volume: 0.13 },
  ],
  complete: [
    { hertz: 523.25, offset: 0, duration: 0.17, volume: 0.14 },
    { hertz: 659.25, offset: 0.055, duration: 0.18, volume: 0.14 },
    { hertz: 783.99, offset: 0.114, duration: 0.20, volume: 0.14 },
    { hertz: 1046.5, offset: 0.18, duration: 0.27, volume: 0.16 },
    { hertz: 1567.98, offset: 0.198, duration: 0.22, volume: 0.04 },
  ],
}

function synthesizeCue(context: AudioContext, kind: TypingFeedbackKind) {
  const notes = cues[kind]
  const sampleRate = context.sampleRate
  const duration = Math.max(...notes.map(note => note.offset + note.duration))
  const buffer = context.createBuffer(1, Math.ceil(duration * sampleRate), sampleRate)
  const samples = buffer.getChannelData(0)
  const overtone = kind === 'wrong' ? 3 : 2.07

  for (const note of notes) {
    const start = Math.round(note.offset * sampleRate)
    const length = Math.min(Math.round(note.duration * sampleRate), samples.length - start)
    for (let index = 0; index < length; index++) {
      const elapsed = index / sampleRate
      const decay = 1 - index / length
      const envelope = Math.min(elapsed / 0.005, 1) * decay ** 2
      const phase = 2 * Math.PI * note.hertz * elapsed
      const wave = Math.sin(phase) + 0.24 * decay * Math.sin(overtone * phase)
      samples[start + index] += wave * envelope * note.volume
    }
  }

  return buffer
}

export function createTypingSound() {
  const buffers = new Map<TypingFeedbackKind, AudioBuffer>()
  let context: AudioContext | undefined
  let active: { source: AudioBufferSourceNode; gain: GainNode } | undefined
  let latestRequest = 0

  function stopActive() {
    if (!active || !context) return
    const { source, gain } = active
    active = undefined
    const now = context.currentTime
    if (context.state === 'running') {
      gain.gain.setValueAtTime(1, now)
      gain.gain.linearRampToValueAtTime(0, now + 0.012)
      source.stop(now + 0.012)
    } else {
      source.stop()
    }
  }

  function stop() {
    latestRequest++
    stopActive()
  }

  async function play(kind: TypingFeedbackKind) {
    if (typeof AudioContext === 'undefined') return
    const request = ++latestRequest

    try {
      const player = context ??= new AudioContext()
      if (player.state !== 'running') await player.resume()
      if (request !== latestRequest || player.state !== 'running') return

      let buffer = buffers.get(kind)
      if (!buffer) {
        buffer = synthesizeCue(player, kind)
        buffers.set(kind, buffer)
      }

      stopActive()
      const source = player.createBufferSource()
      const gain = player.createGain()
      source.buffer = buffer
      source.connect(gain)
      gain.connect(player.destination)
      source.onended = () => {
        source.disconnect()
        gain.disconnect()
        if (active?.source === source) active = undefined
      }
      source.start()
      active = { source, gain }
    } catch {
      // The visual feedback remains available if the browser denies playback.
    }
  }

  function dispose() {
    stop()
    if (context && context.state !== 'closed') void context.close().catch(() => {})
    context = undefined
    buffers.clear()
  }

  return { play, stop, dispose }
}
