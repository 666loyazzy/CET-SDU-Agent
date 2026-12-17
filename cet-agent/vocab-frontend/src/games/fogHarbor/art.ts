export function paintTools(canvas: HTMLCanvasElement) {
  const context = canvas.getContext('2d')
  if (!context) return null
  const ctx = context
  ctx.imageSmoothingEnabled = false
  function box(x: number, y: number, w: number, h: number, c: string | CanvasGradient) {
    ctx.fillStyle = c
    ctx.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h))
  }
  function stroke(x: number, y: number, x2: number, y2: number, c: string, thick = 1) {
    const count = Math.max(1, Math.ceil(Math.max(Math.abs(x2 - x), Math.abs(y2 - y))))
    for (let i = 0; i <= count; i++) {
      box(x + ((x2 - x) * i) / count, y + ((y2 - y) * i) / count, thick, thick, c)
    }
  }
  function circle(x: number, y: number, rad: number, c: string) {
    for (let j = -rad; j <= rad; j++) {
      const half = Math.floor(Math.sqrt(rad * rad - j * j))
      box(x - half, y + j, half * 2 + 1, 1, c)
    }
  }
  function shape(points: number[][], c: string) {
    const top = Math.ceil(Math.min(...points.map((point) => point[1])))
    const bottom = Math.floor(Math.max(...points.map((point) => point[1])))
    for (let row = top; row <= bottom; row++) {
      const xs = []
      for (let k = 0; k < points.length; k++) {
        const [x, y] = points[k],
          [nx, ny] = points[(k + 1) % points.length]
        if ((y <= row && ny > row) || (ny <= row && y > row))
          xs.push(x + ((row - y) * (nx - x)) / (ny - y))
      }
      xs.sort((a, b) => a - b)
      for (let i = 0; i + 1 < xs.length; i += 2)
        box(Math.round(xs[i]), row, Math.round(xs[i + 1]) - Math.round(xs[i]) + 1, 1, c)
    }
  }
  return { ctx, box, stroke, circle, shape }
}
export function drawCase(canvas: HTMLCanvasElement, bag: { color: string; clasp: string }) {
  const tools = paintTools(canvas)
  if (!tools) return
  const { box, stroke, ctx } = tools
  ctx.clearRect(0, 0, 60, 32)
  box(5, 27, 50, 2, '#312c4730')
  box(20, 2, 20, 8, '#38263c')
  box(22, 3, 16, 2, '#9c5b3a')
  box(24, 5, 12, 4, '#574453')
  box(3, 9, 54, 17, '#30283f')
  box(5, 7, 50, 21, '#30283f')
  box(5, 10, 50, 15, '#7c402e')
  box(7, 9, 46, 17, '#a35b38')
  box(7, 10, 46, 2, '#d58c51')
  box(5, 15, 50, 2, '#553142')
  box(7, 24, 46, 2, '#6f3b35')
  for (const x of [12, 44]) {
    box(x, 9, 4, 17, '#523339')
    box(x + 1, 9, 1, 17, '#855041')
    box(x, 14, 4, 5, '#eab769')
    box(x + 1, 15, 2, 2, '#814332')
  }
  box(25, 12, 10, 10, '#392738')
  box(26, 13, 8, 8, bag.clasp)
  box(26, 13, 8, 2, '#fff2cb')
  box(29, 16, 2, 3, '#553641')
  stroke(38, 4, 41, 12, '#eacd91')
  box(37, 10, 9, 12, '#372a37')
  box(38, 11, 7, 10, bag.color)
  box(40, 12, 2, 2, '#fff7dd')
  box(39, 16, 5, 1, '#fff5d7')
  box(39, 18, 4, 1, '#fff5d7')
}
export function drawPortrait(canvas: HTMLCanvasElement, staff: boolean) {
  const tools = paintTools(canvas)
  if (!tools) return
  const { box, circle, stroke } = tools
  const hair = staff ? '#3a3443' : '#663337'
  box(0, 0, 24, 24, staff ? '#496b7f' : '#e39467')
  circle(12, 12, 10, staff ? '#79a2a5' : '#ffc78c')
  box(4, 20, 16, 5, '#1e2941')
  box(8, 17, 8, 7, '#fff0d3')
  box(10, 16, 4, 5, '#d38860')
  box(5, 5, 14, 12, hair)
  if (!staff) {
    box(4, 8, 4, 13, hair)
    box(16, 8, 4, 13, hair)
    box(14, 3, 4, 5, hair)
  }
  box(7, 7, 10, 10, '#ffcc94')
  box(8, 16, 8, 2, '#f4ab78')
  box(6, 11, 12, 3, '#ffcc94')
  box(8, 11, 2, 2, '#322a3e')
  box(14, 11, 2, 2, '#322a3e')
  box(11, 15, 3, 1, '#a24f48')
  box(7, 13, 3, 1, '#f59367')
  box(15, 13, 2, 1, '#f59367')
  box(5, 5, 14, 3, hair)
  box(7, 7, 4, 3, hair)
  box(10, 7, 3, 2, hair)
  if (staff) {
    box(6, 3, 12, 4, '#233751')
    box(4, 6, 16, 2, '#182d43')
    box(10, 4, 4, 2, '#ffc674')
    stroke(7, 19, 11, 23, '#508aa2', 2)
    stroke(17, 19, 13, 23, '#508aa2', 2)
  } else {
    box(7, 4, 8, 1, '#994d3d')
    box(16, 6, 2, 2, '#fcbb58')
    box(12, 20, 2, 4, '#bf4547')
  }
}

export type Scene =
  | 'dock'
  | 'boat'
  | 'depot'
  | 'sea'
  | 'radio'
  | 'stage'
  | 'show'
  | 'cafe'
  | 'tower'
  | 'archive'
  | 'locker'
  | 'shuttle'

export function drawHarbor(view: HTMLCanvasElement, place: Scene, amount = 1) {
  const w = Math.max(
    168,
    Math.round((113 * (view.clientWidth || 624)) / (view.clientHeight || 189))
  )
  if (view.width !== w) view.width = w
  if (view.height !== 113) view.height = 113
  const tools = paintTools(view)
  if (!tools) return
  const { ctx, box, stroke, circle, shape } = tools
  const night = ['stage', 'show', 'sea', 'shuttle', 'tower', 'archive', 'locker'].includes(place)
  const sky = ctx.createLinearGradient(0, 0, 0, 75)
  sky.addColorStop(0, night ? '#191d4c' : '#303966')
  sky.addColorStop(0.5, night ? '#41437a' : '#9a6290')
  sky.addColorStop(1, night ? '#b06b87' : '#fcb078')
  box(0, 0, w, 113, sky)
  let seed = 45
  const rng = () => {
    seed = (seed * 16807) % 2147483647
    return seed / 2147483647
  }
  const ink = '#14233c',
    dark = '#242a4d',
    gold = '#ffd588',
    light = '#fff0b9',
    coral = '#de6651'
  for (let t = 0; t < Math.round(w / 4); t++) {
    const x = Math.floor(rng() * w),
      y = Math.floor(rng() * 46)
    box(x, y, 1, 1, t % 4 ? '#e6b0af' : '#fff2c4')
    if (t % 16 === 0) {
      box(x - 1, y, 3, 1, '#e4cbb2')
      box(x, y - 1, 1, 3, '#fff3c9')
    }
  }
  const moon = Math.round(w * 0.74)
  circle(moon, 23, 15, '#ffd08926')
  circle(moon, 23, 12, '#ffebbd36')
  circle(moon, 23, 10, '#ffe5a5')
  circle(moon - 3, 19, 2, '#ffd798')
  circle(moon + 4, 24, 2, '#ffd798')
  for (let i = 0; i < 9; i++) {
    const x = rng() * w,
      y = 26 + rng() * 23
    box(x, y, 10 + rng() * 32, 1, '#ffd0a34a')
    box(x + 5, y - 1, 5 + rng() * 11, 1, '#ffd0a338')
  }
  for (let j = 0; j < 2; j++) {
    const pts = [[0, 70]]
    for (let x = -9; x < w + 14; x += 11)
      pts.push([x, 43 + 7 * j + rng() * 10 + 4 * Math.sin(x / 14)])
    pts.push([w + 10, 71])
    shape(pts, j ? '#4d466a' : '#796081')
  }
  for (let x = 0; x < w; x += 4 + Math.floor(rng() * 7)) {
    const h = Math.floor(3 + rng() * 12)
    box(x, 67 - h, 8, h, dark)
    if (x % 3 === 0) box(x, 64 - h, 3, 3, dark)
    for (let y = 69 - h; y < 65; y += 4)
      for (let win = 1; win < 7; win += 3)
        if (rng() > 0.53) box(x + win, y, 1 + rng(), 2, rng() > 0.5 ? gold : '#e79472')
  }
  box(0, 66, w, 47, '#1e3454')
  for (let y = 67; y < 113; y += 2) {
    for (let x = 0; x < w; x += 3 + Math.floor(rng() * 11))
      box(x, y, 1 + rng() * 9, 1, rng() > 0.5 ? '#3e5872' : '#6b587a')
    const span = (y - 60) / 3
    box(moon - span * rng(), y, 2 + span * rng(), 1, rng() > 0.25 ? '#f4a678' : '#ffda92')
  }
  function lightHouse(x: number, y: number) {
    shape(
      [
        [x - 6, y],
        [x - 3, y - 20],
        [x + 4, y - 20],
        [x + 7, y]
      ],
      '#ffdfac'
    )
    box(x - 4, y - 16, 9, 5, '#d6574c')
    box(x - 5, y - 7, 11, 4, '#d6574c')
    box(x - 6, y - 22, 13, 2, ink)
    box(x - 4, y - 28, 9, 6, dark)
    box(x - 3, y - 27, 7, 4, light)
    shape(
      [
        [x - 6, y - 28],
        [x, y - 33],
        [x + 7, y - 28]
      ],
      coral
    )
    box(x, y - 35, 1, 3, ink)
    shape(
      [
        [x - 3, y - 26],
        [x - 65, y - 33],
        [x - 65, y - 20]
      ],
      '#fff5b62b'
    )
    box(x - 10, y, 24, 3, ink)
  }
  if (place !== 'stage' && place !== 'show') lightHouse(Math.round(w * 0.9), 67)
  function lamp(x: number, bottom: number, high: number) {
    box(x - 1, bottom - high, 3, high, ink)
    box(x - 2, bottom - 5, 5, 5, ink)
    box(x - 4, bottom - high - 7, 9, 8, ink)
    box(x - 3, bottom - high - 6, 7, 5, gold)
    box(x, bottom - high - 5, 1, 4, light)
    shape(
      [
        [x - 5, bottom - high - 7],
        [x, bottom - high - 12],
        [x + 6, bottom - high - 7]
      ],
      ink
    )
    circle(x, bottom - high - 4, 10, '#ffc87123')
    circle(x, bottom - high - 4, 6, '#ffce6736')
  }
  function bunting(x1: number, y1: number, x2: number, y2: number, flags: number) {
    let lastX = x1,
      lastY = y1
    for (let i = 1; i <= flags; i++) {
      const at = i / flags
      const x = x1 + (x2 - x1) * at,
        y = y1 + (y2 - y1) * at + 8 * Math.sin(Math.PI * at)
      stroke(lastX, lastY, x, y, ink)
      if (i < flags) {
        shape(
          [
            [x - 3, y],
            [x + 3, y],
            [x, y + 6]
          ],
          [coral, '#f9bf69', '#8cd0be'][i % 3]
        )
        box(x - 1, y, 2, 1, light)
      }
      lastX = x
      lastY = y
    }
  }
  function passenger(x: number, y: number, coat: string, hat: boolean, violin: boolean) {
    box(x - 4, y - 10, 3, 10, ink)
    box(x + 1, y - 10, 3, 10, ink)
    box(x - 4, y - 2, 4, 2, '#0b1b31')
    box(x + 1, y - 2, 5, 2, '#0b1b31')
    box(x - 5, y - 18, 10, 11, coat)
    box(x - 7, y - 16, 3, 8, coat)
    box(x + 5, y - 16, 2, 8, coat)
    box(x - 7, y - 9, 2, 2, '#edaa78')
    box(x + 5, y - 9, 2, 2, '#f2b583')
    box(x - 5, y - 26, 10, 8, '#482b38')
    box(x - 3, y - 24, 9, 6, '#fbc187')
    box(x + 3, y - 23, 1, 2, ink)
    box(x - 5, y - 25, 4, 7, '#623537')
    box(x - 4, y - 19, 10, 2, '#f0aa5d')
    if (hat) {
      box(x - 5, y - 27, 10, 4, '#234463')
      box(x - 5, y - 25, 13, 2, ink)
      box(x, y - 27, 2, 2, gold)
    } else {
      box(x - 7, y - 24, 3, 10, '#633238')
      box(x - 4, y - 27, 7, 3, '#843b35')
      box(x - 5, y - 25, 2, 2, gold)
    }
    if (violin) {
      box(x + 5, y - 12, 6, 10, '#863c2d')
      box(x + 6, y - 13, 4, 11, '#c76c3e')
      box(x + 7, y - 19, 2, 10, '#814036')
      box(x + 4, y - 10, 8, 2, '#e7964c')
    }
  }
  function ship(x: number, y: number) {
    shape(
      [
        [x - 47, y - 12],
        [x + 49, y - 12],
        [x + 35, y],
        [x - 38, y]
      ],
      ink
    )
    box(x - 43, y - 10, 86, 3, coral)
    box(x - 38, y - 4, 75, 2, '#538094')
    box(x - 36, y - 24, 67, 12, '#f1c899')
    box(x - 39, y - 25, 74, 3, '#fff0bd')
    box(x - 34, y - 15, 65, 3, '#c25349')
    for (let q = -32; q < 28; q += 8) {
      box(x + q, y - 21, 6, 5, dark)
      box(x + q + 1, y - 20, 4, 3, q % 3 ? gold : '#eba672')
    }
    box(x - 12, y - 35, 32, 10, '#ffc794')
    box(x - 15, y - 36, 38, 2, '#843a3f')
    for (let q = -10; q < 19; q += 7) {
      box(x + q, y - 33, 5, 6, '#355976')
      box(x + q + 1, y - 33, 1, 5, '#88a5ae')
    }
    box(x - 29, y - 38, 9, 13, dark)
    box(x - 29, y - 35, 9, 5, coral)
    box(x + 5, y - 48, 1, 12, ink)
    box(x + 6, y - 48, 8, 5, coral)
    box(x + 6, y - 46, 7, 1, '#ffba6b')
    box(x + 34, y - 18, 1, 6, ink)
    box(x + 42, y - 18, 1, 6, ink)
    box(x + 32, y - 18, 12, 1, ink)
    for (let q = -25; q <= 25; q += 10) circle(x + q, y - 6, 1, light)
    box(x - 39, y, 76, 1, '#a7b9ba')
    for (let a = 0; a < 7; a++)
      box(x - 39 + rng() * 70, y + 1 + rng() * 5, 2 + rng() * 11, 1, '#9cb0bc')
  }
  function floor(y: number, color: string) {
    box(0, y, w, 113 - y, color)
    for (let i = y + 2; i < 113; i += 5) {
      box(0, i, w, 1, '#422c3e')
      for (let x = -(i % 7) * 8; x <= w; x += 49) box(x, i - 4, 1, 4, '#422c3e')
    }
    for (let j = 0; j < Math.round(w * 0.3); j++)
      box(rng() * w, y + rng() * (113 - y), rng() * 8, 1, '#ffc27b32')
  }
  if (['dock', 'boat', 'sea'].includes(place)) {
    const sail = place === 'sea'
    const anchor = sail ? 0.5 : 0.62
    const pos = Math.round(w * anchor + (sail ? (amount - 0.45) * 34 : 0))
    ship(pos, 82)
    if (!sail) {
      floor(95, '#a4614c')
      box(0, 90, Math.round(w * 0.48), 6, '#704140')
      for (let x = 2; x < w * 0.48; x += 26) {
        box(x, 80, 5, 15, '#503043')
        box(x, 80, 5, 2, '#d98d55')
      }
      lamp(Math.round(w * 0.14), 94, 49)
      bunting(-7, 13, Math.round(w * 0.14), 39, 6)
      bunting(Math.round(w * 0.14), 39, Math.round(w * 0.49), 5, Math.max(6, Math.round(w / 26)))
      passenger(Math.round(w * 0.31), 97, '#b94e43', false, place === 'boat')
      passenger(Math.round(w * 0.41), 96, '#365d76', true, false)
      for (const start of [w * 0.03, w * 0.86]) {
        const x = Math.round(start)
        box(x, 82, 20, 18, '#53323a')
        box(x + 1, 83, 18, 16, '#ad633b')
        stroke(x + 1, 83, x + 18, 98, '#d79856', 2)
        stroke(x + 17, 83, x + 1, 98, '#d79856', 2)
        box(x, 82, 20, 2, '#e8a65c')
        box(x, 97, 20, 2, '#774036')
      }
    } else {
      for (let j = 0; j < 11; j++)
        box(pos - 42 - rng() * 30, 82 + rng() * 5, 5 + rng() * 13, 1, '#d2c7be')
      box(0, 103, w, 10, ink)
      box(0, 103, w, 2, '#795271')
      lamp(Math.round(w * 0.12), 109, 40)
    }
  }
  if (place === 'cafe') {
    floor(84, '#78423c')
    const x = Math.round(w * 0.55)
    for (const post of [0, x - 53, x + 48, w - 5]) {
      box(post, 0, 6, 85, '#492d38')
      box(post + 1, 0, 2, 85, '#945248')
    }
    box(0, 0, w, 9, ink)
    for (let i = 0; i < w + 9; i += 13) {
      const c = i % 26 ? '#da6251' : '#ffcf8e'
      box(i, 7, 13, 11, c)
      circle(i + 6, 18, 6, c)
      box(i, 8, 13, 2, '#35153235')
    }
    for (const pos of [x - 35, x + 35]) {
      box(pos, 11, 1, 25, ink)
      circle(pos, 38, 13, '#ffb73f39')
      circle(pos, 38, 5, light)
      shape(
        [
          [pos, 28],
          [pos - 9, 38],
          [pos + 9, 38]
        ],
        '#436570'
      )
      box(pos - 9, 37, 19, 2, ink)
    }
    passenger(x + 16, 82, '#388674', true, false)
    box(0, 72, w, 31, '#6e3233')
    for (let i = 1; i < w; i += 9) box(i, 75, 6, 25, '#904039')
    box(0, 70, w, 5, '#cc7944')
    box(0, 70, w, 2, gold)
    box(0, 99, w, 3, '#462c36')
    box(x - 13, 56, 22, 14, ink)
    box(x - 10, 58, 16, 5, '#77b49c')
    for (let i = 0; i < 5; i++) box(x - 9 + i * 3, 65, 2, 2, light)
    box(x - 8, 46, 11, 10, '#fff2c5')
    for (let i = 0; i < 3; i++) box(x - 6, 48 + i * 2, 7 - i, 1, '#916444')
    for (const pos of [x - 33, x + 35]) {
      box(pos, 62, 12, 6, light)
      box(pos + 11, 63, 4, 4, light)
      box(pos - 2, 68, 17, 2, '#ffd383')
      for (let k = 0; k < 6; k++) box(pos + 4 + Math.sin(k), 60 - k * 2, 2, 2, '#fff7da99')
    }
    passenger(Math.round(w * 0.23), 106, '#bd5147', false, false)
  }
  if (place === 'tower') {
    const x = Math.floor(w * 0.5)
    floor(88, '#524060')
    box(x - 18, 43, 37, 47, ink)
    box(x - 14, 44, 29, 43, '#8e5057')
    box(x - 11, 61, 23, 24, '#492f48')
    for (let k = 0; k < 3; k++) box(x - 8 + k * 7, 65, 3, 13, gold)
    box(x - 20, 56, 41, 4, '#dda668')
    shape(
      [
        [x - 23, 35],
        [x, 8],
        [x + 24, 35]
      ],
      ink
    )
    shape(
      [
        [x - 14, 31],
        [x, 11],
        [x + 14, 31]
      ],
      '#347081'
    )
    box(x - 19, 33, 39, 13, ink)
    circle(x, 43, 13, '#ce7a42')
    circle(x, 43, 11, light)
    stroke(x, 43, x - 5, 46, ink, 2)
    stroke(x, 43, x + 7, 39, ink)
    circle(x, 43, 1, ink)
    box(x, 4, 1, 8, ink)
    box(x + 1, 4, 7, 4, coral)
    for (const dir of [-1, 1]) {
      const p = x + dir * 49
      box(p - 21, 53, 43, 35, ink)
      box(p - 19, 57, 39, 31, '#9c5350')
      shape(
        [
          [p - 24, 54],
          [p, 41],
          [p + 25, 54]
        ],
        '#2e5269'
      )
      for (const dx of [-14, 10]) box(p + dx, 62, 5, 13, gold)
      box(p - 6, 68, 13, 20, '#442f43')
      if (dir === 1) circle(p, 60, 4, light)
      else
        shape(
          [
            [p, 55],
            [p - 5, 64],
            [p + 6, 64]
          ],
          light
        )
      lamp(p + dir * 22, 96, 31)
    }
    passenger(x - 23, 102, '#c95b54', false, false)
  }
  if (place === 'archive' || place === 'locker') {
    const center = Math.round(w * 0.5)
    floor(89, '#794448')
    box(0, 0, w, 7, ink)
    for (const dir of [-1, 1]) {
      const x = dir === 1 ? center + 32 : 0
      box(x, 0, center - 31, 90, '#4d3140')
      for (let y = 6; y < 84; y += 20) {
        box(x, y, center - 32, 17, ink)
        for (let i = x + 3; i < x + center - 40; i += 6) {
          const height = 10 + Math.round(rng() * 6)
          box(
            i,
            y + 17 - height,
            5,
            height,
            ['#9b4946', '#a67342', '#40727b', '#894855'][Math.floor(rng() * 4)]
          )
          box(i + 1, y + 20 - height, 3, 3, '#ebc27f')
        }
        box(x, y + 17, center - 32, 2, '#af643e')
      }
    }
    if (place === 'locker') {
      box(center - 46, 13, 92, 86, ink)
      for (let i = -1; i <= 1; i++) {
        const x = center + i * 29
        box(x - 13, 16, 27, 80, i ? '#466077' : '#42857c')
        box(x - 12, 17, 24, 2, '#9bc6ad')
        for (let j = 0; j < 3; j++) box(x - 7, 24 + j * 4, 15, 2, ink)
        box(x - 8, 47, 16, 10, ink)
        for (let j = 0; j < 3; j++) box(x - 6 + j * 5, 50, 3, 5, i ? '#ab7959' : light)
        box(x + 7, 61, 3, 10, gold)
      }
    } else {
      lamp(center, 85, 50)
      box(center - 56, 74, 112, 24, '#542f34')
      box(center - 58, 70, 116, 5, '#dea368')
      for (let i = 0; i < 4; i++)
        box(center - 31 + i * 2, 67 - i * 3, 22, 3, i % 2 ? gold : '#fff3c3')
      box(center + 6, 67, 23, 3, light)
      passenger(center + 37, 102, '#337787', true, false)
    }
  }
  if (place === 'shuttle') {
    const x = Math.round(w * 0.5)
    floor(84, '#363654')
    for (let k = 1; k < w; k += 28) box(k, 98, 16, 2, '#dba780')
    lamp(x - 74, 88, 45)
    box(x - 56, 43, 112, 41, ink)
    box(x - 53, 46, 106, 35, '#31928f')
    box(x - 53, 46, 106, 4, light)
    box(x - 53, 68, 106, 6, gold)
    for (let i = 0; i < 6; i++) {
      const pos = x - 50 + i * 15
      box(pos, 52, 13, 13, ink)
      box(pos + 1, 53, 11, 10, '#40546e')
      if (i % 3) circle(pos + 6, 60, 3, '#e8a478')
      stroke(pos + 2, 58, pos + 6, 54, '#77a8b3')
    }
    box(x + 40, 52, 11, 28, ink)
    box(x + 42, 54, 7, 13, '#6598a0')
    box(x + 52, 72, 5, 3, light)
    for (const p of [x - 34, x + 31]) {
      circle(p, 82, 8, ink)
      circle(p, 82, 4, '#68768e')
      circle(p, 82, 2, light)
    }
    passenger(x + 63, 95, '#c35444', false, true)
  }
  if (place === 'depot') {
    floor(86, '#955441')
    box(0, 0, w, 9, ink)
    box(0, 9, w, 3, '#995344')
    for (const x of [0, Math.round(w * 0.39), w - 8]) {
      box(x, 0, 8, 88, '#492e39')
      box(x + 5, 8, 2, 80, '#aa6747')
    }
    box(0, 58, Math.round(w * 0.4), 3, '#56313a')
    box(0, 70, Math.round(w * 0.4), 18, '#874637')
    const x = Math.round(w * 0.46)
    box(x, 13, w - x - 7, 76, '#542e36')
    for (let y = 16; y <= 66; y += 23) {
      box(x + 2, y, w - x - 11, 20, '#2d2639')
      for (let j = x + 6; j < w - 23; j += 23) {
        const h = 8 + Math.floor(rng() * 7),
          color = ['#995a36', '#337379', '#9c4342', '#99553a'][Math.floor(rng() * 4)]
        box(j + 5, y + 17 - h, 8, 4, '#dfb17e')
        box(j + 6, y + 18 - h, 6, 3, ink)
        box(j, y + 20 - h, 18, h, color)
        box(j, y + 20 - h, 18, 2, '#ffcf793b')
        box(j + 3, y + 20 - h, 2, h, '#3e2b39')
        box(j + 13, y + 20 - h, 2, h, '#3e2b39')
        box(j + 8, y + 22 - h, 3, 3, gold)
      }
      box(x, y + 20, w - x - 7, 2, '#c47b4c')
    }
    const clerkX = Math.round(w * 0.29)
    passenger(clerkX, 84, '#2d485f', true, false)
    box(0, 75, w * 0.47, 21, '#70423a')
    box(0, 74, w * 0.48, 4, '#cc824c')
    for (let j = 3; j < w * 0.44; j += 14) box(j, 79, 2, 16, '#5c3237')
    box(clerkX + 4, 72, 17, 2, '#ffebbd')
    box(clerkX + 6, 70, 16, 2, '#eed3a6')
    lamp(Math.round(w * 0.11), 74, 24)
    passenger(Math.round(w * 0.61), 103, '#bc5147', false, false)
  }
  if (place === 'radio') {
    for (const x of [0, Math.round(w * 0.22), Math.round(w * 0.78), w - 5]) {
      box(x, 0, 5, 79, ink)
      box(x + 1, 0, 1, 79, '#884c50')
    }
    box(0, 0, w, 9, ink)
    box(0, 43, w, 3, ink)
    box(0, 72, w, 5, dark)
    floor(78, '#824538')
    const x = Math.round(w / 2) - 62
    box(x + 3, 39, 122, 58, '#1a1f38')
    box(x, 37, 122, 57, '#743c31')
    box(x + 2, 39, 118, 53, '#c47647')
    box(x + 5, 42, 112, 47, '#ecb272')
    box(x + 8, 45, 59, 41, '#513543')
    for (let j = 0; j < 10; j++) box(x + 10 + j * 6, 46, 3, 39, '#895448')
    for (let j = 0; j < 10; j++) box(x + 9, 48 + 4 * j, 57, 2, '#301f3499')
    box(x + 70, 45, 45, 17, ink)
    box(x + 72, 47, 41, 13, '#e6b36a')
    for (let j = 0; j < 13; j++) box(x + 74 + 3 * j, 48, 1, j % 3 === 0 ? 6 : 3, '#5b3743')
    box(x + 94, 47, 2, 13, '#c4413b')
    for (const a of [81, 104]) {
      circle(x + a, 75, 9, ink)
      circle(x + a, 75, 7, '#945438')
      circle(x + a, 75, 5, '#613a3f')
      box(x + a, 69, 1, 4, gold)
    }
    stroke(x + 15, 38, x - 7, 11, '#d0b594', 2)
    circle(x - 7, 11, 2, gold)
    box(x + 26, 31, 27, 6, ink)
    box(x + 29, 33, 21, 4, '#86607b')
    if (w > 238) {
      lamp(25, 85, 40)
      box(w - 59, 81, 30, 16, '#472a38')
      box(w - 57, 78, 28, 16, '#edcf9c')
      for (let y = 81; y < 92; y += 3) box(w - 54, y, 22, 1, '#a47962')
      stroke(w - 40, 78, w - 27, 96, '#334565', 2)
    }
  }
  if (place === 'stage' || place === 'show') {
    const done = place === 'show'
    const mid = Math.round(w * 0.5),
      width = Math.round(w * 0.65),
      left = mid - Math.round(width / 2),
      right = left + width
    const lights = done ? 3 : 1
    box(left, 25, width, 57, '#222346')
    box(left, 30, width, 44, '#363058')
    for (let i = 0; i < width; i += 5) box(left + i, 26, 2, 54, '#552c4b')
    box(left - 3, 19, width + 6, 6, ink)
    for (const x of [left - 1, right - 3]) {
      box(x, 18, 5, 75, ink)
      for (let i = 22; i < 86; i += 6) stroke(x, i, x + 4, i + 4, '#705367')
    }
    for (let t = 0; t < 3; t++) {
      const x = Math.round(left + (width * (t + 1)) / 4)
      box(x - 5, 21, 11, 8, ink)
      const on = t < lights
      box(x - 3, 25, 7, 4, on ? light : '#71627b')
      if (on) {
        shape(
          [
            [x - 3, 29],
            [x + 3, 29],
            [x + 22, 80],
            [x - 22, 80]
          ],
          ['#ffb65758', '#8af4eb65', '#ffe5ab62'][t]
        )
        box(x - 19, 78, 38, 3, '#ffe69b88')
      }
    }
    bunting(0, 32, left, 20, 5)
    bunting(right, 20, w, 27, 5)
    floor(82, '#7e4b4c')
    box(left - 8, 81, width + 16, 7, ink)
    box(left - 8, 80, width + 16, 2, '#ce815c')
    passenger(mid, 80, '#bb514b', false, true)
    for (const x of [left + 8, right - 21]) {
      box(x, 59, 14, 22, '#0c2034')
      box(x + 1, 60, 12, 20, '#2e3046')
      circle(x + 7, 65, 3, '#111b35')
      circle(x + 7, 74, 5, '#111b35')
      circle(x + 7, 74, 2, '#64526b')
    }
    if (done) {
      for (let k = 0; k < Math.round(w / 4); k++) {
        const x = rng() * w,
          y = 6 + rng() * 72
        box(x, y, 1 + rng(), 1 + rng() * 2, [gold, '#fd906f', '#7aede0', '#e4b5ea'][k % 4])
      }
      for (let i = 0; i < 3; i++) {
        const x = Math.round(w * [0.13, 0.68, 0.87][i]),
          y = [30, 13, 39][i]
        for (let a = 0; a < 14; a++) {
          const r = (7 + rng() * 11) * amount,
            theta = (2 * Math.PI * a) / 14
          stroke(
            x + Math.cos(theta) * r * 0.7,
            y + Math.sin(theta) * r * 0.7,
            x + Math.cos(theta) * r,
            y + Math.sin(theta) * r,
            [gold, '#f79899', '#9ef4f0'][i]
          )
        }
      }
    }
    for (let i = 0; i < w; i += 9 + Math.floor(rng() * 8)) {
      const y = 96 + rng() * 10
      circle(i, y, 5, ink)
      box(i - 6, y + 4, 13, 14, ink)
      if (rng() > 0.42) {
        stroke(i + 5, y + 7, i + 9, y - 8, ink, 2)
        stroke(i + 9, y - 8, i + 11, y - 13, rng() > 0.5 ? gold : '#9ff2ea', 2)
      }
    }
  }
}
