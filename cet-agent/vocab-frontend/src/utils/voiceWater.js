const cols = 169, rows = 129, step = 1 / 120
const cx = (cols - 1) / 2, cy = (rows - 1) / 2
const clamp = (x, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, x))
const mix = (a, b, rate) => a + (b - a) * (1 - Math.exp(-rate * step))

export function createWater() {
  const size = cols * rows
  const height = new Float32Array(size)
  const damping = new Float32Array(size)
  let speed = new Float32Array(size), next = new Float32Array(size)
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      const edge = Math.min(x, y, cols - 1 - x, rows - 1 - y)
      const shore = .037 + .011 * Math.cos(.13 * x + .21 * y)
      damping[y * cols + x] = .9955 - shore * clamp(1 - edge / 10) ** 2
    }
  }

  const drop = { lift: 0, lean: 0, level: 0, tone: 0, stretch: 0, splash: 0, age: 1 }
  let velocity = 0, twist = 0, phase = 0, previous = 0, budget = 0, brightness = 0
  let running = false, checks = 0, attack = 0

  function push(x0, y0, radius, force) {
    const spread = radius * radius
    for (let y = Math.floor(y0 - 3 * radius); y <= y0 + 3 * radius; y++) {
      for (let x = Math.floor(x0 - 3 * radius); x <= x0 + 3 * radius; x++) {
        const k = ((x - x0) ** 2 + (y - y0) ** 2) / spread
        if (k < 9) speed[y * cols + x] += force * (1 - k * .5) * Math.exp(-.5 * k)
      }
    }
  }

  function propagate() {
    for (let y = 1; y < rows - 1; y++) {
      const i = y * cols
      height[i] = height[i + 1]
      height[i + cols - 1] = height[i + cols - 2]
      speed[i] = speed[i + 1]
      speed[i + cols - 1] = speed[i + cols - 2]
    }
    for (let x = 0; x < cols; x++) {
      height[x] = height[x + cols]
      height[size - cols + x] = height[size - 2 * cols + x]
      speed[x] = speed[x + cols]
      speed[size - cols + x] = speed[size - 2 * cols + x]
    }
    for (let y = 1; y < rows - 1; y++) {
      for (let i = y * cols + 1, end = (y + 1) * cols - 1; i < end; i++) {
        const h = height[i], v = speed[i]
        const bend = height[i - 1] + height[i + 1] + height[i - cols] + height[i + cols] - 4 * h
        const drag = speed[i - 1] + speed[i + 1] + speed[i - cols] + speed[i + cols] - 4 * v
        next[i] = (v + .336 * bend + .018 * drag - .00021 * h) * damping[i]
      }
    }
    const old = speed
    speed = next
    next = old
    for (let i = cols; i < size - cols; i++) height[i] += speed[i]
  }

  function settled() {
    if (Math.abs(drop.lift) + Math.abs(velocity) > .001) return false
    let sum = 0
    for (let i = cols; i < size - cols; i++) {
      sum += height[i] ** 2 + 12 * speed[i] ** 2
      if (sum > size * 0.00000048) return false
    }
    return true
  }

  function advance(frame, seconds) {
    const intensity = clamp((frame?.level || 0) - .004) ** .9
    if (intensity > .002) running = true
    if (!running) return false
    let energy = 0, moment = 0
    if (frame?.bands?.length > 1) {
      for (let i = 0; i < frame.bands.length; i++) {
        energy += frame.bands[i]
        moment += i * frame.bands[i]
      }
    }
    const spectral = energy > .01 ? moment / (energy * (frame.bands.length - 1)) : 0
    const tone = frame?.pitch ? clamp(Math.log2(frame.pitch / 85) / 2.45) : clamp(spectral * .8)
    budget += Math.min(.125, seconds)
    while (budget >= step) {
      budget -= step
      const impulse = Math.max(0, intensity - previous)
      previous = intensity
      attack = attack * .9 + impulse
      drop.level = mix(drop.level, intensity, intensity > drop.level ? 48 : 12)
      drop.tone = mix(drop.tone, tone, intensity > .002 ? 19 : .9)
      brightness = mix(brightness, spectral, 15)
      velocity += step * (270 * (drop.level - drop.lift) - 12 * velocity) + impulse * 6.7
      drop.lift += velocity * step
      twist += step * (179 * (drop.level * (drop.tone * 2 - 1) - drop.lean) - 11 * twist)
      drop.lean += twist * step
      drop.age += step
      if (attack > .18 && drop.age > .48) {
        drop.age = 0
        drop.splash = 0
      }
      if (drop.age < .085) drop.splash = Math.max(drop.splash, attack)
      if (intensity > .002) {
        phase += step * (1.85 + 3.8 * drop.tone) * Math.PI * 2
        const dx = 4.7 * drop.lean, dy = 2.1 * (brightness - .25)
        const drive = drop.level * (.065 + .047 * drop.tone) * Math.sin(phase) + velocity * .004
        push(cx + dx, cy + dy, 4.8 - 2.45 * drop.tone, drive + impulse * .84)
        push(cx - 6 + dx, cy - dy, 2.45, (.021 * Math.cos(phase * 1.24) + impulse * .32) * drop.level)
        push(cx + 7 + dx, cy + 1 + dy, 2.8, (.023 * Math.sin(phase * .8) + impulse * .29) * drop.level)
        if (impulse > .01) push(cx + (brightness - .35) * 39, cy - 5 + 6 * Math.cos(phase), 2.3, impulse * .75)
      }
      drop.stretch = mix(drop.stretch, clamp(velocity * .035 + .12 * drop.level * Math.cos(phase), -.31, .39), 28)
      propagate()
      if (++checks >= 24) {
        checks = 0
        if (intensity <= .002 && settled()) {
          reset()
          break
        }
      }
    }
    return true
  }

  function reset() {
    height.fill(0)
    speed.fill(0)
    next.fill(0)
    running = false
    drop.lift = drop.lean = drop.level = drop.tone = drop.stretch = drop.splash = 0
    drop.age = 1
    velocity = twist = phase = previous = budget = brightness = checks = attack = 0
  }

  return { height, drop, advance, cols, rows, reset, get moving() { return running } }
}
