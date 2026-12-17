const hzStep = 100,
  columns = 160,
  fftSize = 1024
const real = new Float32Array(fftSize),
  imag = new Float32Array(fftSize),
  reverse = new Uint16Array(fftSize)
const cos = new Float32Array(fftSize / 2),
  sin = new Float32Array(fftSize / 2)
for (let i = 0; i < fftSize; i++) {
  reverse[i] = (reverse[i >> 1] >> 1) | ((i & 1) << 9)
  if (i < fftSize / 2) {
    cos[i] = Math.cos((-2 * Math.PI * i) / fftSize)
    sin[i] = Math.sin((-2 * Math.PI * i) / fftSize)
  }
}
function spectrum(buffer, end, rate) {
  const size = Math.min(Math.floor(0.023 * rate), fftSize)
  for (let j = 0; j < fftSize; j++) {
    real[reverse[j]] =
      j < size
        ? (buffer[end - size + j] || 0) * (0.5 - 0.5 * Math.cos((2 * Math.PI * j) / (size - 1)))
        : 0
    imag[j] = 0
  }
  for (let half = 1; half < fftSize; half *= 2) {
    const stride = fftSize / (half * 2)
    for (let start = 0; start < fftSize; start += half * 2)
      for (let i = 0; i < half; i++) {
        const a = start + i,
          b = a + half,
          k = i * stride
        const rx = cos[k] * real[b] - sin[k] * imag[b],
          ix = sin[k] * real[b] + cos[k] * imag[b]
        real[b] = real[a] - rx
        imag[b] = imag[a] - ix
        real[a] += rx
        imag[a] += ix
      }
  }
  const bins = new Uint8Array(columns)
  for (let i = 0; i < columns; i++) {
    const j = Math.round(((((i + 0.5) * 8000) / columns) * fftSize) / rate)
    const mag = (Math.hypot(real[j], imag[j]) * 4) / size
    bins[i] = Math.min(255, Math.max(0, Math.round((20 * Math.log10(mag + 0.0000001) + 83) * 3.48)))
  }
  return bins
}
function analyseFrame(data, end, rate) {
  let power = 0,
    mean = 0
  const n = Math.round(0.016 * rate)
  for (let i = end - n; i < end; i++) {
    const v = data[i] || 0
    power += v * v
    mean += v
  }
  const rms = Math.sqrt(Math.max(0, power / n - (mean / n) ** 2))
  const db = rms > 0.0001 ? 20 * Math.log10(rms) : -Infinity
  const wave = new Float32Array(4)
  const step = rate / 400
  for (let j = 0; j < 4; j++) {
    let peak = 0
    for (let i = Math.floor(end - (4 - j) * step); i < Math.floor(end - (3 - j) * step); i++)
      peak = Math.max(peak, Math.abs(data[i] || 0))
    wave[j] = peak
  }
  return { db, wave }
}

const clamp = (v, a, b) => Math.max(a, Math.min(b, v))

export function replayTrack(buffer) {
  const data = buffer.getChannelData(0)
  const rate = buffer.sampleRate
  const duration = buffer.duration
  const frames = Array.from({ length: Math.ceil(duration * hzStep) }, (_, i) =>
    analyseFrame(data, Math.min(data.length, Math.round(((i + 1) * rate) / hzStep)), rate)
  )
  const at = (time) => {
    const index = clamp(Math.ceil(time * hzStep) - 1, 0, frames.length - 1)
    const frame = frames[index]
    if (frame && !frame.bins)
      frame.bins = spectrum(
        data,
        Math.min(data.length, Math.round(((index + 1) * rate) / hzStep)),
        rate
      )
    return frame
  }
  return { frames, duration, at }
}

export function replayRenderer(canvas) {
  const scr = canvas.getContext('2d')
  const smoothing = new Float32Array(24),
    momentum = new Float32Array(24)
  let frames = [],
    previous = -1
  const streamFrame = (index) => frames[index]
  function pathFrom(points, move = true) {
    const last = points.length - 1
    if (move) scr.moveTo(...points[0])
    else scr.lineTo(...points[0])
    for (let i = 1; i < last; i++) {
      const a = points[i],
        b = points[i + 1]
      scr.quadraticCurveTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    }
    scr.lineTo(...points[last])
  }
  function gradient(x, y, a, b, stops) {
    const g = scr.createLinearGradient(x, y, a, b)
    for (const [s, col] of stops) g.addColorStop(s, col)
    return g
  }
  function field(w, h, hi, x, y) {
    scr.fillStyle = gradient(0, 0, 0, h, [
      [0, '#0c1a37'],
      [0.56, '#0a1c3c'],
      [1, '#081630']
    ])
    scr.fillRect(0, 0, w, h)
    const strength = clamp(hi, 0, 1)
    const glow = scr.createRadialGradient(x, y, 0, x, y, h * 1.22)
    glow.addColorStop(0, 'rgba(25,116,228,' + (0.13 + strength * 0.32) + ')')
    glow.addColorStop(1, 'rgba(12,61,128,0)')
    scr.fillStyle = glow
    scr.fillRect(0, 0, w, h)
  }
  function plotWaves(lo, hi, h, now, step) {
    const cy = h * 0.5
    const left = lo - 16
    const n = Math.max(1, Math.ceil((hi - left) / 2))
    const a = [],
      b = [],
      c = [],
      d = [],
      detail = []
    const scale = step / hzStep
    const offset = Math.max(0, now * hzStep - 0.01)
    const measure = (i) => {
      const frame = streamFrame(Math.floor(i / 4))
      return frame ? frame.wave[((i % 4) + 4) % 4] : 0
    }
    for (let j = 0; j <= n; j++) {
      const i = 4 * (offset - ((hi - left) * (1 - j / n)) / scale)
      const k = Math.floor(i),
        bias = i - k
      const peak = measure(k) * (1 - bias) + measure(k + 1) * bias
      const sample = streamFrame(Math.floor(i / 4))
      const rms = sample?.db > -62 ? Math.pow(10, sample.db / 20) : 0
      const gain = clamp(((hi - left) * j) / n / Math.min(85, hi * 0.23), 0, 1)
      const appear = clamp(((hi - left) * (1 - j / n)) / 34, 0, 1)
      const amp = (Math.pow(peak, 0.73) * 0.54 + Math.pow(rms, 0.7) * 0.51) * gain
      const tall = clamp(amp, 0, 0.95) * h * 0.495 * (1 + 0.12 * appear * (1 - appear))
      const x = hi - (hi - left) * (1 - j / n)
      const body = Math.pow(rms, 0.64) * h * 0.685 * gain
      const upper = Math.min(0.462 * h, 0.44 * tall + 0.75 * body)
      const lower = Math.min(0.435 * h, 0.59 * tall + 0.57 * body)
      a.push([x, cy - upper])
      b.push([x, cy + lower])
      c.push([x, cy - tall])
      d.push([x, cy + tall * 0.95])
      detail.push([x, cy - peak * h * 0.38, cy + peak * h * 0.4])
    }
    const paint = (up, down, fill, stroke, width, blur) => {
      scr.beginPath()
      pathFrom(up)
      pathFrom(down.reverse(), false)
      scr.closePath()
      scr.fillStyle = fill
      scr.fill()
      scr.strokeStyle = stroke
      scr.lineWidth = width
      if (blur) {
        scr.shadowBlur = blur
        scr.shadowColor = '#3188ffb0'
      }
      scr.stroke()
      scr.shadowBlur = 0
    }
    scr.strokeStyle = '#4876a88c'
    scr.lineWidth = 1
    scr.beginPath()
    scr.moveTo(left, cy)
    scr.lineTo(hi, cy)
    scr.stroke()
    const waveColor = gradient(left, 0, hi, 0, [
      [0, '#3061c344'],
      [0.36, '#327affbb'],
      [0.7, '#18abe9'],
      [1, '#57ede4']
    ])
    paint(a, b, waveColor, '#68ccffae', 1.7, 10)
    const fill = gradient(0, 0, 0, h, [
      [0, '#6de7ff'],
      [0.27, '#18a4ff'],
      [0.5, '#2464e5'],
      [0.75, '#434be7'],
      [1, '#7c9cff']
    ])
    paint(c, d, fill, '#adf7ffb8', 1.1, 0)
    scr.lineWidth = 1
    scr.strokeStyle = '#cbedff5e'
    scr.beginPath()
    for (let i = 0; i < detail.length; i += 2) {
      const [x, y, z] = detail[i]
      if (z - y > 2) {
        scr.moveTo(x, y)
        scr.lineTo(x, z)
      }
    }
    scr.stroke()
    scr.fillStyle = gradient(0, 0, hi, 0, [
      [0, '#091832ee'],
      [0.16, '#0a1b394d'],
      [0.7, '#10265200'],
      [1, '#3effde29']
    ])
    scr.fillRect(left, 0, hi - left, h)
    scr.fillStyle = '#c5faff'
    scr.fillRect(hi - 1, cy - 1.5, 2, 3)
  }
  function plotPitch(lo, hi, h, now, step) {
    let run = []
    function flush() {
      if (run.length >= 2) {
        scr.beginPath()
        pathFrom(run)
        scr.lineWidth = 3.5
        scr.strokeStyle = '#68f2cc'
        scr.shadowColor = '#32d9bd'
        scr.shadowBlur = 9
        scr.stroke()
        scr.shadowBlur = 0
        scr.lineTo(run.at(-1)[0], h)
        scr.lineTo(run[0][0], h)
        scr.closePath()
        scr.fillStyle = gradient(0, 0, 0, h, [
          [0, '#38ffcb85'],
          [1, '#12c8ca00']
        ])
        scr.fill()
      }
      run = []
    }
    let pitch = 0
    for (let i = Math.floor((now - (hi - lo) / step) * hzStep) - 1; i < now * hzStep; i++) {
      const f = streamFrame(i)
      if (!f?.pitch || Math.abs(f.pitch - pitch) > Math.max(80, pitch * 0.4)) flush()
      if (f?.pitch) run.push([hi - (now - i / hzStep) * step, mapY(f.pitch, h, range)])
      pitch = f?.pitch || 0
    }
    if (run.length) {
      const [, y] = run.at(-1)
      run.push([hi, y])
      scr.fillStyle = '#61ffda33'
      scr.beginPath()
      scr.arc(hi, y, 12, 0, 2 * Math.PI)
      scr.fill()
      scr.fillStyle = '#c3ffeb'
      scr.beginPath()
      scr.arc(hi, y, 5, 0, 2 * Math.PI)
      scr.fill()
    }
    flush()
  }
  function plotHeat(lo, hi, h, now, step) {
    const full = (spec.width * step) / hzStep
    const left = hi - now * step
    if (!spec.width) return
    if (!liveMode && wrapped && muted) {
      const distance = (lastSound() - firstSound()) * step
      let x = left + firstSound() * step
      while (x + distance > lo) {
        scr.drawImage(
          spec,
          firstSound() * hzStep,
          0,
          (distance * hzStep) / step,
          columns,
          x,
          0,
          distance + 0.45,
          h
        )
        x -= distance
      }
      return
    }
    scr.drawImage(spec, left, 0, full, h)
  }
  function bandPanel(x, w, h, f, dt, reset) {
    const count = w < 68 ? 11 : w < 104 ? 14 : 24
    const size = w / count
    const low = 1,
      high = columns
    const floor = h * 0.84
    scr.fillStyle = '#0612298c'
    scr.fillRect(x - 11, 0, w + 26, h)
    scr.fillStyle = '#b7ccea'
    scr.font = '500 11px system-ui'
    scr.textAlign = 'center'
    scr.fillText(w < 68 ? '频谱' : '实时频谱', x + w / 2, h * 0.136)
    const fill = gradient(0, floor, 0, h * 0.18, [
      [0, '#2780fa'],
      [0.5, '#31ceea'],
      [1, '#88f4c4']
    ])
    for (let j = 0; j < count; j++) {
      const a = Math.floor(low * Math.pow(high, j / count)) - 1
      const b = Math.max(a + 1, Math.ceil(low * Math.pow(high, (j + 1) / count)) - 1)
      let peak = 0
      if (f) for (let k = a; k < b; k++) peak = Math.max(peak, f.bins[k])
      const target = clamp((peak - 38) / 192, 0, 1)
      if (reset) {
        smoothing[j] = target
        momentum[j] = 0
      } else {
        const count = Math.ceil(dt * 160)
        for (let k = 0; k < count; k++) {
          const rate = target > smoothing[j] ? 42 : 21
          momentum[j] +=
            ((rate * rate * (target - smoothing[j]) - 1.53 * rate * momentum[j]) * dt) / count
          smoothing[j] += (momentum[j] * dt) / count
        }
      }
      const highBar = 2 + clamp(smoothing[j], 0, 1) * h * 0.635
      scr.fillStyle = fill
      scr.beginPath()
      scr.roundRect(x + (j + 0.16) * size, floor - highBar, size * 0.68, highBar, 1.5)
      scr.fill()
    }
    scr.fillStyle = '#96b3d4'
    scr.textAlign = 'left'
    scr.fillText('低', x, h * 0.94)
    scr.textAlign = 'right'
    scr.fillText('高', x + w, h * 0.94)
  }

  return function render(track, time, still, ended = false) {
    const w = canvas.clientWidth,
      h = canvas.clientHeight
    if (!w || !h) return
    const ratio = Math.min(2, window.devicePixelRatio || 1)
    const width = Math.round(w * ratio),
      height = Math.round(h * ratio)
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width
      canvas.height = height
      scr.setTransform(ratio, 0, 0, ratio, 0, 0)
    }
    const right = Math.max(1, w - clamp(w * 0.2, 49, 208) - 26)
    const now = clamp(time, 0, track.duration)
    const dt = now - previous
    const reset = frames !== track.frames || dt < 0 || dt > 0.12 || still
    previous = now
    frames = track.frames
    const f = ended ? null : track.at(now)
    const level = f?.db > -60 ? clamp((f.db + 53) / 45, 0, 1) : 0
    const span = still
      ? Math.max(0.01, track.duration)
      : clamp(track.duration, 0.55, clamp(right / 300, 1.3, 2.6))
    const step = right / span
    const head = still ? step * now : right
    const y = h * 0.5
    field(w, h, still ? 0 : level, still ? right : head, y)
    scr.save()
    scr.beginPath()
    scr.rect(0, 0, right + 1, h)
    scr.clip()
    const interval = span / (right < 280 ? 3 : 6)
    const grid = interval < 0.25 ? 0.2 : interval < 0.5 ? 0.5 : Math.ceil(interval)
    const end = still ? track.duration : now
    for (let i = Math.floor(end / grid) * grid; i >= end - span; i -= grid) {
      const x = right - (end - i) * step
      scr.strokeStyle = '#afd3ff1b'
      scr.lineWidth = 1
      scr.beginPath()
      scr.moveTo(x, 12)
      scr.lineTo(x, h - 12)
      scr.stroke()
    }
    plotWaves(0, right, h, end, step)
    scr.restore()
    scr.fillStyle = gradient(0, 0, 0, h, [
      [0, '#91d6ff29'],
      [0.5, '#c8f7ffed'],
      [1, '#91d6ff29']
    ])
    scr.fillRect(head, 0, 1.75, h)
    scr.beginPath()
    scr.arc(head, y, 4 + level * 5, 0, Math.PI * 2)
    scr.fillStyle = '#8deeff44'
    scr.fill()
    scr.beginPath()
    scr.arc(head, y, 2 + level * 2, 0, Math.PI * 2)
    scr.fillStyle = '#edffff'
    scr.fill()
    bandPanel(right + 14, w - right - 26, h, f, Math.min(dt, 0.095), reset || ended)
  }
}
