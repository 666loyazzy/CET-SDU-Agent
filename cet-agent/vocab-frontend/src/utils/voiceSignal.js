const MIN_PITCH = 55
const MAX_PITCH = 1000
const BAND_COUNT = 32
const WAVE_SIZE = 256

function pitchDetector(length, sampleRate) {
  const stride = Math.max(1, Math.round(sampleRate / 10000))
  const rate = sampleRate / stride
  const size = Math.floor(Math.min(length, sampleRate * 0.05) / stride)
  const maxLag = Math.min(Math.floor(size * 0.6), Math.ceil(rate / MIN_PITCH))
  const minCorrelation = size < rate * 0.025 ? 0.88 : 0.7
  const signal = new Float32Array(size)
  const correlation = new Float32Array(maxLag + 2)

  return samples => {
    let mean = 0
    let energy = 0
    let offset = samples.length - size * stride
    for (let i = 0; i < size; i++) {
      let value = 0
      for (let j = 0; j < stride; j++) value += samples[offset++]
      value /= stride
      signal[i] = value
      mean += value
      energy += value * value
    }
    mean /= size
    if (!(energy / size - mean * mean > 1e-7)) return 0
    let previous = signal[0]
    for (let i = 0; i < size; i++) {
      const current = signal[i]
      const next = signal[i + 1] ?? current
      signal[i] = (previous + 2 * current + next) * 0.25 - mean
      previous = current
    }

    for (let lag = 1; lag <= maxLag + 1; lag++) {
      let product = 0
      let power = 0
      for (let i = lag; i < size; i++) {
        const a = signal[i]
        const b = signal[i - lag]
        product += a * b
        power += a * a + b * b
      }
      correlation[lag] = power > 0 ? 2 * product / power : 0
    }

    let best = 0
    let period = 0
    let zeroCrossing = 1
    while (zeroCrossing <= maxLag && correlation[zeroCrossing] > 0) zeroCrossing++
    for (let lag = zeroCrossing + 1; lag <= maxLag; lag++) {
      const left = correlation[lag - 1]
      const center = correlation[lag]
      const right = correlation[lag + 1]
      if (center < minCorrelation || center <= left || center < right) continue
      const shift = 0.5 * (left - right) / (left + right - 2 * center)
      const score = center + 0.25 * (right - left) * shift
      if (score > best + 0.022) {
        best = score
        period = lag + shift
      }
    }
    if (!period) return 0
    const hz = rate / period
    return hz >= MIN_PITCH - 0.1 && hz <= MAX_PITCH + 0.5 ? hz : 0
  }
}

export function detectPitch(samples, sampleRate) {
  if (!Number.isFinite(sampleRate) || sampleRate <= 0) return 0
  if (!samples || samples.length < Math.max(32, sampleRate * 0.005)) return 0
  return pitchDetector(samples.length, sampleRate)(samples)
}

function envelope(current, target, dt, attack, release) {
  const tau = target > current ? attack : release
  const next = current + (target - current) * (1 - Math.exp(-dt / tau))
  return next < 0.0001 ? 0 : next
}

function createReader(analyser, sampleRate) {
  const samples = new Float32Array(analyser.fftSize)
  const spectrum = new Float32Array(analyser.frequencyBinCount)
  const measurePitch = pitchDetector(samples.length, sampleRate)
  const edges = new Uint16Array(BAND_COUNT + 1)
  const top = Math.min(11000, sampleRate / 2)
  for (let i = 0; i <= BAND_COUNT; i++) {
    const hz = 360 * ((top + 300) / 360) ** (i / BAND_COUNT) - 300
    edges[i] = Math.round(hz * samples.length / sampleRate)
  }

  const waveStride = Math.max(1, Math.round(sampleRate / 16000))
  const windowSize = Math.min(samples.length, Math.round(sampleRate * 0.02))
  let floor = 0.0012

  return (frame, dt) => {
    analyser.getFloatTimeDomainData(samples)

    let mean = 0
    let power = 0
    for (let i = samples.length - windowSize; i < samples.length; i++) {
      mean += samples[i]
      power += samples[i] * samples[i]
    }
    mean /= windowSize
    const rms = Math.sqrt(Math.max(0, power / windowSize - mean * mean)) || 0
    const pitch = rms > floor * 1.4 ? measurePitch(samples) : 0
    if (!pitch) {
      const background = Math.min(0.02, Math.max(0.00065, rms))
      floor = envelope(floor, background, dt, 0.55, 0.12)
    }
    const gate = Math.min(1, Math.max(0, (rms / floor - 1.4) / 1.6))
    const volume = Math.log1p(110 * rms) / Math.log(34)
    frame.level = envelope(frame.level, gate * Math.min(1, volume), dt, 0.007, 0.065)
    const voiced = gate > 0.1 ? pitch : 0
    frame.pitch = voiced && Math.abs(voiced - frame.pitch) < voiced * 0.15
      ? envelope(frame.pitch, voiced, dt, 0.024, 0.024)
      : voiced

    if (gate) analyser.getFloatFrequencyData(spectrum)
    for (let i = 0; i < BAND_COUNT; i++) {
      let energy = 0
      if (gate) {
        for (let bin = edges[i]; bin < edges[i + 1]; bin++) {
          if (Number.isFinite(spectrum[bin])) energy += 10 ** (spectrum[bin] / 10)
        }
      }
      const amplitude = Math.sqrt(energy)
      const target = gate * Math.min(1, Math.log1p(100 * amplitude) / Math.log(26))
      frame.bands[i] = envelope(frame.bands[i], target, dt, 0.008, 0.055)
    }

    if (!gate) {
      frame.wave.fill(0)
      return rms > 1e-7
    }
    const latest = samples.length - WAVE_SIZE * waveStride
    let start = latest
    if (voiced) {
      const earliest = Math.max(0, latest - Math.round(sampleRate / voiced))
      for (let i = latest - 1; i >= earliest; i--) {
        if (samples[i] > samples[start]) start = i
      }
    }
    for (let i = 0; i < WAVE_SIZE; i++) {
      let value = 0
      for (let j = 0; j < waveStride; j++) value += samples[start++]
      frame.wave[i] = Math.max(-1, Math.min(1, (value / waveStride - mean) * gate))
    }
    return rms > 1e-7
  }
}

export function createVoiceContext() {
  const Context = globalThis.AudioContext ?? globalThis.webkitAudioContext
  if (!Context) return null
  let context
  try {
    context = new Context()
    context.resume?.()?.catch(() => {})
  } catch {
    if (!context) return null
  }
  return context
}

export function closeVoiceContext(context) {
  try {
    if (context && context.state !== 'closed') context.close()?.catch(() => {})
  } catch {}
}

export function createVoiceSignal(stream, context = createVoiceContext()) {
  const frame = { level: 0, pitch: 0, bands: new Float32Array(BAND_COUNT), wave: new Float32Array(WAVE_SIZE) }
  let track, source, filter, analyser, analyse
  let terminal = null
  let lastRead = -Infinity
  let lastInput = null

  function silence() {
    lastRead = -Infinity
    lastInput = null
    frame.level = frame.pitch = 0
    frame.bands.fill(0)
    frame.wave.fill(0)
    return frame
  }

  function release(status) {
    if (terminal) return
    terminal = status
    stream?.removeEventListener?.('inactive', dispose)
    track?.removeEventListener?.('ended', dispose)
    for (const node of [source, filter, analyser]) {
      try { node?.disconnect() } catch {}
    }
    closeVoiceContext(context)
    context = track = source = filter = analyser = analyse = stream = null
    silence()
  }

  function dispose() {
    if (terminal) terminal = 'ended'
    else release('ended')
  }

  function status() {
    if (terminal) return terminal
    if (stream.active === false || track.readyState === 'ended') {
      dispose()
      return 'ended'
    }
    if (context.state === 'closed') {
      release('unavailable')
      return 'unavailable'
    }
    if (track.muted || track.enabled === false) return 'muted'
    if (context.state === 'suspended' || context.state === 'interrupted') return 'blocked'
    return 'live'
  }

  function read() {
    if (terminal) return frame
    if (status() !== 'live') return silence()
    const now = performance.now()
    const delta = now - lastRead
    if (delta < 8) return frame
    const dt = Number.isFinite(delta) ? Math.min(0.1, delta / 1000) : 1 / 60
    lastRead = now
    try {
      if (analyse(frame, dt) || lastInput === null) lastInput = now
    } catch {
      release('unavailable')
    }
    return frame
  }

  const signal = {
    read,
    dispose,
    get status() {
      const state = status()
      return state === 'live' && lastInput !== null && lastRead - lastInput >= 1500 ? 'muted' : state
    }
  }

  try {
    track = stream?.getAudioTracks().reduce((first, item) =>
      !first || item.id < first.id ? item : first, null)
    if (stream?.active === false || track?.readyState === 'ended') {
      dispose()
    } else if (!context || !track) {
      release('unavailable')
    } else {
      source = context.createMediaStreamSource(stream)
      analyser = context.createAnalyser()
      analyser.fftSize = Math.max(512, 2 ** Math.ceil(Math.log2(context.sampleRate * 0.04)))
      analyser.smoothingTimeConstant = 0
      if (context.createBiquadFilter) {
        filter = context.createBiquadFilter()
        filter.type = 'highpass'
        filter.frequency.value = 65
        filter.Q.value = -3
        source.connect(filter)
      }
      const input = filter ?? source
      input.connect(analyser)
      analyse = createReader(analyser, context.sampleRate)
      stream.addEventListener?.('inactive', dispose)
      track.addEventListener?.('ended', dispose)
    }
  } catch {
    release('unavailable')
  }
  return signal
}
