type Level = 'CET-4' | 'CET-6'
type Knot = [number, number, number, number]

interface Sheet {
  near: Knot[]
  far: Knot[]
  count: number
  light: number
  twist: number
}

const sheets: Sheet[] = [
  {
    near: [
      [-0.13, 0.65, 0.13, -0.08],
      [0.32, 0.46, 0.15, 0.065],
      [0.59, 0.52, 0.11, -0.053],
      [0.84, 0.19, 0.095, -0.105],
      [1.17, 0.28, 0.14, 0.16]
    ],
    far: [
      [-0.13, 0.78, 0.15, -0.29],
      [0.27, 0.61, 0.14, 0.04],
      [0.55, 0.38, 0.12, -0.2],
      [0.77, 0.25, 0.08, 0.075],
      [1.17, 0.33, 0.1, -0.19]
    ],
    count: 70, light: 0.21, twist: 0.6
  },
  {
    near: [
      [-0.13, 0.76, 0.12, 0.25],
      [0.23, 0.66, 0.13, -0.19],
      [0.51, 0.56, 0.12, 0.115],
      [0.84, 0.68, 0.1, -0.07],
      [1.17, 0.29, 0.11, -0.03]
    ],
    far: [
      [-0.13, 0.52, 0.12, -0.03],
      [0.28, 0.78, 0.15, -0.02],
      [0.53, 0.49, 0.09, -0.063],
      [0.89, 0.56, 0.11, -0.04],
      [1.17, 0.62, 0.13, 0.11]
    ],
    count: 66, light: 0.26, twist: 1.4
  },
  {
    near: [
      [-0.13, 0.38, 0.13, 0.13],
      [0.295, 0.594, 0.15, -0.055],
      [0.54, 0.49, 0.095, -0.063],
      [0.749, 0.291, 0.094, 0.014],
      [1.17, 0.69, 0.17, -0.03]
    ],
    far: [
      [-0.13, 0.77, 0.14, -0.24],
      [0.3, 0.502, 0.14, 0.088],
      [0.566, 0.603, 0.103, -0.09],
      [0.725, 0.284, 0.043, -0.002],
      [1.17, 0.45, 0.19, 0.26]
    ],
    count: 104, light: 0.54, twist: 1.1
  },
  {
    near: [
      [-0.13, 0.63, 0.16, -0.261],
      [0.306, 0.55, 0.141, 0.053],
      [0.512, 0.454, 0.074, -0.105],
      [0.716, 0.265, 0.094, -0.004],
      [1.17, 0.545, 0.217, 0.205]
    ],
    far: [
      [-0.13, 0.387, 0.141, 0.056],
      [0.266, 0.64, 0.163, 0.034],
      [0.541, 0.395, 0.088, -0.145],
      [0.783, 0.334, 0.095, 0.171],
      [1.17, 0.172, 0.171, -0.257]
    ],
    count: 164, light: 1, twist: 0.76
  },
  {
    near: [
      [-0.13, 0.53, 0.137, -0.1],
      [0.258, 0.661, 0.14, 0.071],
      [0.54, 0.51, 0.11, -0.165],
      [0.751, 0.31, 0.075, 0.03],
      [1.17, 0.61, 0.15, -0.15]
    ],
    far: [
      [-0.13, 0.73, 0.147, -0.217],
      [0.36, 0.555, 0.138, 0.043],
      [0.565, 0.462, 0.072, -0.097],
      [0.687, 0.331, 0.057, 0.021],
      [1.17, 0.05, 0.21, -0.05]
    ],
    count: 64, light: 0.45, twist: 1.3
  }
]

const { sin, cos, PI, min, max, exp } = Math
const mix = (a: number, b: number, t: number) => a + (b - a) * t
const bell = (x: number) => exp(-x * x)

function sample(path: Float32Array, u: number, axis: number) {
  const i = Math.floor(u) * 4 + axis
  const t = u - Math.floor(u)
  const s = 1 - t
  return s * s * (s + 3 * t) * path[i] + t * t * (t + 3 * s) * path[i + 4]
    + 3 * s * t * (s * path[i + 2] - t * path[i + 6])
}

export function mountTide(canvas: HTMLCanvasElement, level: Level, playing: boolean): {
  setLevel: (level: Level) => void
  setPlaying: (playing: boolean) => void
  destroy: () => void
} {
  const ctx = canvas.getContext('2d', { alpha: false })
  if (!ctx) {
    const noop = () => {}
    return { setLevel: noop, setPlaying: noop, destroy: noop }
  }

  const background = document.createElement('canvas')
  const sea = background.getContext('2d', { alpha: false })!
  const flare = document.createElement('canvas')
  flare.width = flare.height = 128
  const glow = flare.getContext('2d')!
  const light = glow.createRadialGradient(64, 64, 0, 64, 64, 64)
  light.addColorStop(0, '#d6f4ff')
  light.addColorStop(0.1, '#77c6ffbb')
  light.addColorStop(0.35, '#398aff61')
  light.addColorStop(0.7, '#196eff17')
  light.addColorStop(1, '#1064ff00')
  glow.fillStyle = light
  glow.fillRect(0, 0, 128, 128)

  let seed = 39407
  const random = () => ((seed = Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296
  const threads = sheets.map(({ count }) =>
    Array.from({ length: count }, (_, i) => ({
      depth: (i + random() * 0.68) / count,
      weight: 0.2 + random() ** 3 * 0.8,
      phase: random() * 2 * PI,
      path: new Float32Array(20)
    }))
  )
  const sparks = Array.from({ length: 310 }, () => {
    const sheet = threads[1 + Math.floor(random() * (threads.length - 1))]
    return {
      path: sheet[Math.floor(random() * sheet.length)].path,
      offset: random() * 4,
      speed: 0.09 + random() * 0.31,
      lift: (random() - 0.5) * random() ** 2,
      size: 0.36 + random() ** 4 * 1.15,
      phase: random() * PI * 2
    }
  })
  let width = 0
  let height = 0
  let phone = 0
  let scale = 1
  let time = 0
  let blend = level === 'CET-6' ? 1 : 0
  let target = blend
  let frame = 0
  let last = 0
  let dirty = true
  let visible = true
  let destroyed = false

  function resize() {
    const w = canvas.clientWidth
    const h = canvas.clientHeight
    if (!w || !h) return false
    const ratio = min(window.devicePixelRatio || 1, 2.5, Math.sqrt(3800000 / (w * h)))
    const px = Math.round(w * ratio)
    const py = Math.round(h * ratio)
    if (width === w && height === h && canvas.width === px && canvas.height === py) return true
    width = w
    height = h
    phone = max(0, min(1, (1.2 - w / h) * 1.5))
    scale = max(0.72, min(1.5, Math.sqrt(w * h / 1224000)))
    background.width = canvas.width = px
    background.height = canvas.height = py
    sea.setTransform(px / w, 0, 0, py / h, 0, 0)
    ctx!.setTransform(px / w, 0, 0, py / h, 0, 0)
    const base = sea.createLinearGradient(0, 0, w * 0.24, h)
    base.addColorStop(0, '#06152c')
    base.addColorStop(0.38, '#081f40')
    base.addColorStop(0.69, '#04142d')
    base.addColorStop(1, '#020a1a')
    sea.fillStyle = base
    sea.fillRect(0, 0, w, h)
    sea.globalCompositeOperation = 'lighter'
    sea.globalAlpha = 0.37
    sea.drawImage(flare, w * 0.14, -h * 0.34, w * 1.24, h * 1.3)
    sea.globalAlpha = 0.16
    sea.drawImage(flare, -w * 0.52, h * 0.19, w, h * 0.63)
    sea.fillStyle = '#97cfff'
    for (let j = 0; j < w * h * 0.00032; j++) {
      const x = random()
      const y = random()
      const r = (0.45 + random() ** 4 * 1.5) * scale
      sea.globalAlpha = (0.08 + 0.43 * random()) * bell((y - 0.44) * 3.7)
      sea.fillRect(x * w, y * h, r, r)
    }
    return true
  }

  function shape(path: Float32Array, sheet: Sheet, index: number, depth: number, phase: number) {
    const main = index === 3
    const ripple = depth * PI * 2
    const bow = sin(depth * PI)
    const flutter = sin(phase + time * 1.5) * 0.0016
    for (let k = 0; k < 5; k++) {
      const a = sheet.near[k]
      const b = sheet.far[k]
      const p = k * 1.91 - time * 0.86 + index * 1.3
      const q = p + depth * 2.3
      const crest = k === 3 && (main || index === 2)
      const drag = crest ? 0.38 : 1
      const fold = sheet.twist * bow * (0.042 * sin(p * 0.64 + ripple * 0.64)
        + 0.013 * sin(p + ripple * 1.6) + 0.004 * cos(p * 1.7 + ripple * 3.75))
      const surge = 0.029 * sin(q) + 0.013 * cos(q * 1.63)
      const turn = blend * (0.047 * cos(k * 2.7 + index + 1.7 * depth) - 0.012)
      let x = mix(a[0], b[0], depth) + (0.034 * cos(q * 0.73) + turn * 0.84) * drag
      let y = mix(a[1], b[1], depth) + drag * (surge + turn) + (crest ? 0.68 : 1) * fold + flutter
      if (main && k === 3) {
        x += 0.044 * bow
        y += 0.021 * bow
      }
      x += phone * (k === 3 ? 0.065 : k === 2 ? 0.045 : 0)
      y += phone * (0.46 - y) * 0.16
      const i = k * 4
      path[i] = x * width
      path[i + 1] = y * height
      path[i + 2] = (mix(a[2], b[2], depth) + 0.013 * sin(q + time * 0.31)) * width
      path[i + 3] = (mix(a[3], b[3], depth) + drag * (0.04 * cos(q) + turn)
        + 0.8 * fold + flutter) * height * (1 - phone * 0.33)
    }
  }

  function trace(c: CanvasRenderingContext2D, path: Float32Array) {
    c.beginPath()
    c.moveTo(path[0], path[1])
    for (let k = 4; k < 20; k += 4) {
      c.bezierCurveTo(
        path[k - 4] + path[k - 2], path[k - 3] + path[k - 1],
        path[k] - path[k + 2], path[k + 1] - path[k + 3],
        path[k], path[k + 1]
      )
    }
  }

  function render(c: CanvasRenderingContext2D) {
    c.globalCompositeOperation = 'source-over'
    c.globalAlpha = 1
    c.drawImage(background, 0, 0, width, height)
    c.globalCompositeOperation = 'lighter'
    const peak = threads[3][0].path
    shape(peak, sheets[3], 3, 0, 0)
    const x = peak[12]
    const y = peak[13]
    c.globalAlpha = 0.32 + 0.05 * cos(time * 1.63)
    c.drawImage(flare, x - width * 0.27, y - height * 0.26, width * 0.54, height * 0.52)
    for (let j = 0; j < sheets.length; j++) {
      const sheet = sheets[j]
      const fibers = threads[j]
      if (j === 3) {
        for (let k = 0; k < 24; k++) {
          const u = 1.87 + k * 0.065
          const px = sample(peak, u, 0)
          const py = sample(peak, u, 1)
          const size = (76 + 46 * sin(u * 4 - time)) * scale
          c.globalAlpha = 0.045 + 0.1 * bell((u - 2.93 - 0.19 * sin(time * 1.4)) * 5)
          c.drawImage(flare, px - size, py - size, size * 2, size * 2)
        }
      }
      for (let i = 0; i < fibers.length; i++) {
        const { path, depth, phase, weight } = fibers[i]
        shape(path, sheet, j, depth, phase)
        const band = time * 1.4 - depth * 11 + j * 1.2
        const edge = bell(depth * 16) + 0.56 * bell((1 - depth) * 24)
        const shine = 0.5 + 0.5 * cos(band + 1.4 * sin(depth * 7 + j))
        const silk = sheet.light * (0.27 + 0.78 * edge + shine ** 4 * 0.7)
        if (i % 5 === 0) {
          const g = c.createLinearGradient(0, 0, width, 0)
          const hot = min(0.88, path[12] / width + 0.045 * sin(band * 0.83))
          g.addColorStop(0, '#79c3ff97')
          g.addColorStop(0.18, '#358dfd53')
          g.addColorStop(0.36, '#479aff89')
          g.addColorStop(hot - 0.16, '#5baeffa6')
          g.addColorStop(hot - 0.055, '#9adbffe5')
          g.addColorStop(hot, '#e3f8ff')
          g.addColorStop(hot + 0.065, '#90cbffbb')
          g.addColorStop(1, '#488fff71')
          c.strokeStyle = g
        }
        trace(c, path)
        if (i % 4 === 0) {
          c.lineWidth = (9 + 10 * shine) * scale
          c.globalAlpha = 0.026 * silk
          c.stroke()
        }
        c.lineWidth = (0.43 + weight * 0.64 + edge * 0.26) * scale
        c.globalAlpha = min(0.94, silk * (0.22 + 0.6 * weight))
        c.stroke()
        if (i % 3 === 0) {
          const u = (time * 0.46 + depth * 1.2 + j * 1.77) % 4
          const px = sample(path, u, 0)
          const span = width * (0.052 + 0.073 * weight)
          const streak = c.createLinearGradient(px - span, 0, px + span, 0)
          streak.addColorStop(0, '#65bfff00')
          streak.addColorStop(0.5, '#e4f9ff')
          streak.addColorStop(1, '#69bfff00')
          c.save()
          c.strokeStyle = streak
          c.lineWidth = scale * (0.7 + weight)
          c.globalAlpha = min(1, sheet.light * (0.4 + 0.54 * shine))
          c.stroke()
          c.restore()
        }
      }
    }
    c.fillStyle = '#dbf5ff'
    for (const particle of sparks) {
      const { path, offset, speed, lift, size, phase } = particle
      const u = (offset + time * speed) % 4
      const px = sample(path, u, 0)
      if (px < -10 || px > width + 10) continue
      const py = sample(path, u, 1) + height * lift * (0.19 + 0.11 * sin(phase + time))
      const twinkle = 0.5 + 0.5 * cos(time * (1.7 + size) + phase)
      const r = size * scale * (0.64 + twinkle * 0.6)
      c.globalAlpha = (0.21 + 0.73 * twinkle) * (0.36 + 0.64 * bell((px / width - 0.74) * 3))
      if (r > 0.8) c.drawImage(flare, px - 6 * r, py - 6 * r, 12 * r, 12 * r)
      c.beginPath()
      c.arc(px, py, r, 0, PI * 2)
      c.fill()
    }
    c.globalAlpha = 1
    c.globalCompositeOperation = 'source-over'
  }

  function schedule() {
    if (destroyed || !visible || document.hidden || (!playing && !dirty && blend === target)) {
      if (frame) cancelAnimationFrame(frame)
      frame = last = 0
      return
    }
    if (!frame) frame = requestAnimationFrame(tick)
  }

  function tick(now: number) {
    frame = 0
    if (!dirty && last && now - last < 1000 / 48 - 1) {
      schedule()
      return
    }
    if (dirty && !resize()) {
      last = 0
      return
    }
    const dt = last ? min(0.065, (now - last) / 1000) : 0
    last = now
    if (playing) time += dt
    blend = playing ? mix(blend, target, 1 - exp(-dt * 4.4)) : target
    if (Math.abs(blend - target) < 0.001) blend = target
    render(ctx!)
    dirty = false
    schedule()
  }

  function invalidate() {
    dirty = true
    schedule()
  }

  const sizing = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(invalidate)
  const visibility = typeof IntersectionObserver === 'undefined' ? null :
    new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting
      schedule()
    })
  sizing?.observe(canvas)
  visibility?.observe(canvas)
  window.addEventListener('resize', invalidate)
  document.addEventListener('visibilitychange', schedule)
  schedule()

  return {
    setLevel(next: Level) {
      if (destroyed) return
      target = next === 'CET-6' ? 1 : 0
      schedule()
    },
    setPlaying(next: boolean) {
      if (destroyed || next === playing) return
      playing = next
      last = 0
      schedule()
    },
    destroy() {
      if (destroyed) return
      destroyed = true
      schedule()
      sizing?.disconnect()
      visibility?.disconnect()
      window.removeEventListener('resize', invalidate)
      document.removeEventListener('visibilitychange', schedule)
      background.width = background.height = flare.width = flare.height = 0
    }
  }
}
