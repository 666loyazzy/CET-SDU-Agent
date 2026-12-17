import { paintTools } from '../fogHarbor/art'

type Palette = [string, string, string, string, string, string]
const worlds: Record<string, Palette> = {
  inn: ['#71b1d0', '#ffc98e', '#f6a183', '#b28483', '#74517a', '#fff1cb'],
  rail: ['#263868', '#ed98a4', '#947baf', '#5b5d8c', '#24375e', '#dcecff'],
  orchard: ['#f6b061', '#ffdc83', '#ef994d', '#ab7442', '#4c663b', '#fff1ad'],
  forest: ['#488582', '#edda95', '#a0bb70', '#35746b', '#164a4f', '#f8f0ad'],
  cinema: ['#272851', '#c6648a', '#824872', '#44325a', '#241e40', '#ffe1a0'],
  reef: ['#22c7ce', '#086083', '#186c91', '#155875', '#122f59', '#bcfff4'],
  museum: ['#413875', '#ca84a8', '#8c628b', '#594674', '#302c52', '#ffdb99'],
  news: ['#382855', '#cd537d', '#8d457d', '#543264', '#231e45', '#ffcc8e'],
  orbit: ['#0e133d', '#483481', '#523c98', '#342968', '#191843', '#99f5ed'],
  clockwork: ['#5d3056', '#ee945a', '#ab5541', '#63364c', '#33243d', '#ffdf84'],
  atlas: ['#3c8290', '#f9c489', '#db8b68', '#69658a', '#244553', '#fff1b3']
}

export function paintWorld(
  view: HTMLCanvasElement,
  id: string,
  progress = 0,
  step = 0,
  won = false
) {
  const h = 110
  const w = Math.max(158, Math.round((h * (view.clientWidth || 400)) / (view.clientHeight || 180)))
  if (view.width !== w) view.width = w
  if (view.height !== h) view.height = h
  const tools = paintTools(view)
  if (!tools) return
  const { ctx, box, circle, stroke, shape } = tools
  const [top, skyline, far, mid, near, cream] = worlds[id] || worlds.atlas
  const center = Math.round(w / 2),
    ink = '#1c223a',
    red = '#cc5040',
    gold = '#ffd078',
    snow = '#fff8e5'
  let seed = Array.from(id).reduce((x, c) => x + c.charCodeAt(0), 33)
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  const between = (a: number, b: number) => Math.floor(a + rnd() * (b - a))
  const sky = ctx.createLinearGradient(0, 0, 0, 82)
  sky.addColorStop(0, top)
  sky.addColorStop(1, skyline)
  box(0, 0, w, h, sky)
  const night = ['cinema', 'news', 'rail', 'clockwork', 'museum', 'orbit'].includes(id)
  const sunX = Math.floor(w * (0.78 - 0.42 * progress))
  if (id !== 'reef') {
    for (let i = 0; i < w / 3; i++) {
      const x = between(0, w),
        y = between(0, 52)
      if (night || i % 6 === 0) box(x, y, 1, 1, cream + (i % 3 ? '89' : 'fe'))
      if (i % 15 === 0) {
        box(x - 1, y, 3, 1, cream)
        box(x, y - 1, 1, 3, cream)
      }
    }
    circle(sunX, 22, 24, cream + '18')
    circle(sunX, 22, 16, cream + '40')
    circle(sunX, 22, 12, cream)
    if (night) circle(sunX - 4, 18, 3, '#d87d671e')
    if (id !== 'orbit')
      for (let i = 0; i < w / 19; i++) {
        const x = between(0, w),
          y = between(12, 57)
        box(x, y, between(15, 36), 2, snow + '40')
        box(x + 6, y - 2, between(6, 18), 2, snow + '38')
      }
  }
  function ridge(y: number, col: string, roughness = 13) {
    const p = [[0, h]]
    for (let x = 0; x <= w + 14; x += 12)
      p.push([x, y + Math.round(rnd() * roughness) + Math.sin(x / 20) * 4])
    shape([...p, [w + 14, h]], col)
  }
  function pine(x: number, y: number, l: number, c: string, ice = false) {
    box(x - 1, y - l + 4, 3, l - 3, c)
    for (let j = 0; j < 3; j++) {
      const span = Math.round(l * (0.18 + 0.045 * j)),
        tip = y - l + j * l * 0.19
      shape(
        [
          [x, tip],
          [x - span, tip + l * 0.43],
          [x + span + 1, tip + l * 0.43]
        ],
        c
      )
      if (ice) stroke(x, tip, x - span + 2, tip + l * 0.4, '#b5cce6', 2)
    }
  }
  function clouds(y: number, base: string, shadow: string) {
    for (let x = -5; x < w + 12; x += 14) {
      const r = between(10, 22),
        by = y + between(-4, 4)
      circle(x, by + 3, r, shadow)
      circle(x, by, r - 1, base)
      box(x - 10, by, 22, 11, base)
    }
  }
  function windows(x: number, y: number, width: number, height: number, col = cream) {
    for (let a = 3; a < width - 4; a += 7)
      for (let b = 4; b < height - 4; b += 8)
        box(x + a, y + b, 3, 4, rnd() < 0.38 ? '#131933aa' : col)
  }
  function town(y: number, color: string) {
    for (let x = -6; x < w; x += between(9, 18)) {
      const height = between(8, 34),
        width = between(10, 23)
      box(x, y - height, width, height, color)
      windows(x, y - height, width, height, cream + '9a')
      if (rnd() > 0.7) box(x + 5, y - height - 7, 1, 7, color)
    }
  }
  function balloon(x: number, y: number, r: number, color: string) {
    const base = y + r + 5
    stroke(x - r * 0.6, y + r * 0.5, x - 2, base, ink)
    stroke(x + r * 0.6, y + r * 0.5, x + 2, base, ink)
    circle(x, y, r, ink)
    circle(x, y, r - 1, color)
    for (let j = -r + 1; j < r; j++) {
      const width = Math.round(Math.sqrt((r - 1) ** 2 - j * j))
      box(x - width * 0.36, y + j, width * 0.68 + 1, 1, cream)
      if (width > 5) box(x - width + 1, y + j, 1, 1, '#ffffff6e')
    }
    box(x - 3, y + r - 1, 7, 3, ink)
    box(x - 3, base, 7, 6, ink)
    box(x - 2, base + 1, 5, 3, '#bb6745')
  }
  function signal(x: number, y: number, color: string) {
    box(x, y, 2, 16, ink)
    shape(
      [
        [x + 1, y],
        [x + 14, y + 4],
        [x + 1, y + 8]
      ],
      color
    )
  }
  function cottage(
    x: number,
    y: number,
    width: number,
    height: number,
    color: string,
    roof: string
  ) {
    const left = x - Math.round(width / 2),
      top = y - height
    box(left - 1, top, width + 2, height, ink)
    box(left + 1, top + 2, width - 2, height - 3, color)
    windows(left + 1, top + 1, width - 2, height - 2)
    box(x - 4, y - 13, 9, 13, ink)
    box(x - 2, y - 11, 5, 11, '#643f47')
    box(x + 1, y - 6, 1, 1, cream)
    box(left + 3, top - 11, 5, 12, ink)
    shape(
      [
        [left - 4, top + 3],
        [x, top - width * 0.43],
        [left + width + 5, top + 3]
      ],
      ink
    )
    shape(
      [
        [left - 2, top + 1],
        [x, top - width * 0.43 + 2],
        [left + width + 3, top + 1]
      ],
      roof
    )
    stroke(left - 1, top, x, top - width * 0.43 + 2, '#ffdc9c', 2)
    box(left - 3, top + 2, width + 7, 2, ink)
  }
  function person(x: number, y: number, color: string, hat = false) {
    box(x - 4, y - 5, 3, 6, ink)
    box(x + 1, y - 5, 3, 6, ink)
    box(x - 5, y - 13, 11, 10, ink)
    box(x - 4, y - 12, 9, 7, color)
    box(x - 4, y - 20, 9, 8, ink)
    box(x - 1, y - 18, 6, 5, '#ffc88a')
    box(x + 3, y - 17, 1, 2, ink)
    box(x - 4, y - 13, 10, 2, gold)
    if (hat) {
      box(x - 7, y - 20, 15, 2, ink)
      box(x - 4, y - 23, 9, 4, '#bc7545')
    }
  }
  function train(x: number, y: number) {
    for (let i = 0; i < 4; i++) {
      const a = x - 41 * (i + 1)
      box(a, y - 19, 39, 17, ink)
      box(a + 1, y - 17, 37, 12, '#bd4545')
      box(a, y - 21, 39, 3, snow)
      box(a, y - 6, 39, 2, gold)
      for (let u = 0; u < 4; u++)
        box(a + 3 + u * 9, y - 15, 6, 6, u === step % 4 ? cream : '#ffad58')
      for (const k of [7, 31]) circle(a + k, y - 1, 3, ink)
    }
    box(x, y - 25, 17, 22, ink)
    box(x + 1, y - 23, 15, 17, red)
    box(x - 2, y - 27, 21, 4, ink)
    box(x + 3, y - 20, 10, 8, cream)
    box(x + 7, y - 20, 2, 8, ink)
    box(x + 16, y - 16, 21, 14, ink)
    box(x + 18, y - 14, 17, 8, '#435369')
    box(x + 28, y - 24, 6, 11, ink)
    box(x + 27, y - 25, 8, 3, ink)
    box(x + 21, y - 16, 3, 12, gold)
    box(x + 35, y - 12, 4, 5, cream)
    box(x - 1, y - 6, 41, 3, '#ba4241')
    for (let i = 0; i < 4; i++) {
      circle(x + 5 + i * 9, y - 2, 4, ink)
      circle(x + 5 + i * 9, y - 2, 2, '#a36a58')
    }
    for (let i = 0; i < 9; i++)
      circle(x + 30 - i * 6, y - 30 - 4 * Math.sqrt(i) * 2, 3 + i * 0.6, '#ffeede99')
  }
  if (id === 'rail' || id === 'atlas') {
    ridge(29, far, 20)
    for (let x = -4; x < w + 27; x += 48) {
      const y = between(24, 51)
      shape(
        [
          [x - 39, 76],
          [x, y],
          [x + 44, 76]
        ],
        mid
      )
      shape(
        [
          [x - 13, y + 17],
          [x, y],
          [x + 14, y + 16],
          [x + 6, y + 12],
          [x + 2, y + 18],
          [x - 3, y + 10]
        ],
        cream
      )
    }
    ridge(60, near)
    for (let i = 0; i < w; i += between(9, 17)) pine(i, 81, between(12, 32), near, id === 'rail')
    box(0, 82, w, 28, ink)
    for (let x = -12; x < w + 8; x += 29) {
      circle(x, 104, 11, mid)
      box(x - 11, 103, 23, 7, mid)
    }
    box(0, 80, w, 4, cream)
    box(0, 79, w, 2, ink)
    train(Math.min(w - 47, center - 8 + Math.floor(progress * w * 0.35)), 76)
    if (id === 'rail') {
      for (let x = 0; x < w; x += between(10, 22)) pine(x, 116, between(12, 30), ink, true)
      for (let k = 0; k < w / 3; k++) box(between(0, w), between(10, 108), 1, 1, snow)
    } else {
      balloon(center + 53, 28, 13, red)
      balloon(center - 66, 22, 8, '#39718c')
      for (let i = 0; i < 4; i++) pine(w - 8 - i * 12, 113, between(30, 48), near)
    }
  }
  if (id === 'inn') {
    ridge(46, far)
    clouds(79, '#f7d7ba', '#da95a1')
    const x = center
    shape(
      [
        [x - 60, 79],
        [x + 56, 79],
        [x + 5, 106],
        [x - 17, 103]
      ],
      near
    )
    box(x - 56, 76, 112, 6, '#626b4b')
    cottage(x - 23, 77, 28, 21, '#bc6050', '#694053')
    cottage(x + 25, 77, 31, 21, '#d38259', '#623d56')
    cottage(x, 77, 36, 37, '#b76250', '#98364a')
    circle(x, 35, 5, ink)
    circle(x, 35, 3, cream)
    signal(x + 11, 18, red)
    pine(x - 45, 79, 26, '#2f5960')
    pine(x + 47, 78, 24, '#33505d')
    balloon(Math.round(w * 0.18), 35, 12, '#a23c48')
    balloon(Math.round(w * 0.85), 44 - step * 3, 14, '#276f82')
    clouds(119, '#fff3d7', '#ffdcbd')
  }
  if (id === 'orchard' || id === 'forest') {
    ridge(33, far, 15)
    ridge(53, mid)
    for (let i = 0; i < w; i += 10) pine(i, 75, between(12, 28), mid)
    box(0, 75, w, 35, near)
    shape(
      [
        [center - 8, 75],
        [center + 3, 75],
        [center + 31, 110],
        [center - 39, 110]
      ],
      id === 'forest' ? '#438e91' : '#d79c4c'
    )
    if (id === 'orchard') {
      const x = center - 40
      box(x, 58, 80, 34, ink)
      box(x + 3, 59, 74, 30, '#9c5a3c')
      box(x + 5, 63, 70, 15, '#552f31')
      for (let i = 0; i < 8; i++) {
        box(x + i * 10, 47, 10, 14, i % 2 ? '#cb4d38' : '#ffedac')
        circle(x + i * 10 + 5, 60, 5, i % 2 ? '#cb4d38' : '#ffedac')
      }
      box(x - 3, 46, 86, 3, ink)
      box(x + 1, 79, 78, 3, gold)
      for (let i = 0; i < 3; i++) {
        const a = x + 5 + 24 * i
        box(a, 83, 21, 8, '#63332b')
        for (let u = 0; u < 5; u++)
          circle(a + 3 + u * 4, 77 - (u % 2) * 2, 3, [red, '#b6c858', '#ffab3b'][(i + step) % 3])
      }
      person(x + 64, 97, '#42786a', true)
      for (const u of [-1, 1]) {
        const a = center + u * Math.round(w * 0.33)
        box(a - 4, 50, 9, 49, '#693735')
        for (let j = 0; j < 13; j++)
          circle(a + between(-17, 18), between(39, 66), 13, j % 2 ? '#667333' : '#75873b')
        for (let j = 0; j < 17; j++)
          circle(a + between(-20, 19), between(36, 70), 3, j % 3 ? '#e6502f' : gold)
      }
    } else {
      for (const u of [-1, 1])
        for (let i = 0; i < w * 0.28; i += 16) {
          const x = u === -1 ? i : w - i
          pine(x, between(88, 121), between(59, 109), i % 3 ? near : ink)
        }
      cottage(center + 25, 77, 24, 16, '#b75e42', ink)
      for (let i = 0; i < 8; i++)
        box(center + between(-13, 10), 77 + i * 4, between(4, 12), 1, '#a4dfcf')
      person(center - 26, 91, '#e57a33', true)
      const bx = center - 12 + step * 4,
        by = 34 + Math.round(Math.sin(step) * 5)
      shape(
        [
          [bx - 16, by - 10],
          [bx - 1, by - 2],
          [bx + 13, by - 10],
          [bx + 6, by + 2],
          [bx, by + 5],
          [bx - 8, by + 1]
        ],
        ink
      )
      box(bx - 2, by - 1, 8, 5, '#eaac56')
      box(bx + 3, by - 3, 5, 5, snow)
      box(bx + 8, by, 4, 1, '#cc673e')
    }
    for (let j = 0; j < w / 4; j++)
      circle(between(0, w), between(102, 117), between(3, 9), j % 3 ? ink : near)
    for (let j = 0; j < w / 7; j++) box(between(0, w), between(82, 108), 2, 2, gold)
  }
  if (id === 'cinema' || id === 'museum' || id === 'news' || id === 'clockwork') {
    ridge(41, far)
    town(79, mid)
    town(96, near)
    box(0, 94, w, 16, ink)
  }
  if (id === 'reef') {
    for (let j = 0; j < 9; j++) {
      const x = between(0, w)
      shape(
        [
          [x, 0],
          [x + between(4, 12), 0],
          [x - 30, 85],
          [x - 58, 92]
        ],
        '#afeed91a'
      )
    }
    ridge(57, mid)
    ridge(77, near)
    const x = center - 17 + Math.round(progress * 35),
      y = 43 + Math.round(Math.cos(step * 1.8) * 6)
    shape(
      [
        [x - 12, y],
        [x - 29, y - 14],
        [x - 24, y + 1],
        [x - 34, y + 8]
      ],
      '#225c65'
    )
    shape(
      [
        [x + 12, y + 3],
        [x + 6, y + 24],
        [x + 19, y + 13],
        [x + 20, y]
      ],
      '#2d8077'
    )
    shape(
      [
        [x + 7, y - 5],
        [x + 22, y - 20],
        [x + 23, y + 2]
      ],
      '#228077'
    )
    circle(x + 24, y - 2, 7, ink)
    circle(x + 24, y - 2, 6, '#95cc85')
    circle(x + 26, y - 3, 2, ink)
    for (let j = -12; j <= 12; j++) {
      const a = Math.round(21 * Math.sqrt(1 - (j / 12) ** 2))
      box(x - a, y + j, 2 * a + 1, 1, j < 8 ? '#1c5054' : '#f1d48c')
    }
    for (let i = 0; i < 5; i++)
      circle(x - 13 + i * 6, y - (i % 2 ? 3 : 1), 4, i % 2 ? '#40976e' : '#6db969')
    circle(x + 9, y - 4, 4, cream)
    circle(x + 11, y - 5, 4, '#36745d')
    for (let i = 0; i < 9; i++) {
      const bx = x + 31 + between(3, 18),
        by = between(3, 37)
      circle(bx, by, between(1, 3), '#c8ffff8c')
      box(bx, by - 1, 1, 1, cream)
    }
    for (let i = 0; i < 10; i++) {
      const a = between(1, w),
        b = between(64, 85),
        col = i % 2 ? gold : '#fc956c'
      shape(
        [
          [a - 6, b - 3],
          [a + 4, b],
          [a - 6, b + 4]
        ],
        col
      )
      box(a, b - 1, 6, 3, col)
      box(a + 4, b - 1, 1, 1, ink)
    }
    for (let x = 0; x < w; x += between(8, 16)) {
      const y = between(80, 108),
        c = ['#ff7772', '#f6ab65', '#1ca39c', '#b26291'][between(0, 4)]
      box(x, y, 4, 110 - y, c)
      box(x - 5, y + 7, 14, 3, c)
      box(x - 6, y + 1, 3, 8, c)
      box(x + 7, y - 2, 3, 12, c)
      box(x, y, 3, 2, snow)
    }
    ridge(99, ink, 7)
    const r = 39
    for (const dir of [-1, 1])
      for (const side of [-1, 1]) {
        const dx = x + dir * r,
          dy = y + side * 25
        box(dx, dy, 1, side * -8, cream)
        box(dx, dy, dir * -9, 1, cream)
      }
  }
  if (id === 'cinema') {
    const left = center - 56
    box(left - 3, 17, 118, 68, ink)
    box(left, 20, 112, 61, '#ffdf9c')
    const x = center - 13 + step * 4
    circle(x, 42, 16, '#ff9356')
    for (let k = 0; k < 6; k++) box(x - 17, 44 + k * 3, 34, 1, '#ffdf9c')
    for (let i = left; i < left + 112; i += 8) {
      const v = between(5, 20)
      box(i, 81 - v, 8, v, '#a5504e')
    }
    for (const dx of [-45, 31]) pine(center + dx, 81, 39, '#613450')
    person(center, 77, '#bc5756', true)
    box(left - 1, 81, 114, 4, ink)
    for (const a of [left + 3, left + 105]) box(a, 84, 5, 10, ink)
    for (let i = 0; i < w; i += 7) {
      circle(i, 14 + Math.round(Math.sin((i / w) * 6.28) * 5), 1, cream)
    }
    for (let i = 1; i < w; i += 14) {
      circle(i, between(90, 99), 6, ink)
      box(i - 6, 98, 12, 12, '#963346')
      box(i - 4, 99, 9, 3, '#ce5256')
    }
    const camera = center - 57
    shape(
      [
        [camera, 87],
        [left + 111, 20],
        [left + 111, 80]
      ],
      '#fffbbe1a'
    )
    box(camera - 16, 83, 18, 12, ink)
    box(camera, 86, 6, 6, ink)
    for (const i of [-12, -2]) {
      circle(camera + i, 80, 6, ink)
      circle(camera + i, 80, 4, '#765476')
      circle(camera + i, 80, 1, ink)
    }
    stroke(camera - 8, 89, camera - 17, 110, ink, 3)
    stroke(camera - 8, 89, camera + 2, 110, ink, 3)
  }
  if (id === 'news') {
    box(0, 0, w, 6, ink)
    for (let i = 0; i < w; i += Math.floor(w / 5)) box(i, 5, 4, 75, ink)
    box(0, 76, w, 35, ink)
    const x = center - 31
    box(x - 4, 31, 75, 47, ink)
    box(x - 1, 34, 69, 40, '#105576')
    box(x + 2, 37, 62, 29, '#2c94a2')
    box(x + 6, 40, 25, 22, '#193b64')
    circle(x + 18, 51, 9, '#65c3ba')
    circle(x + 16, 51, 6, '#207385')
    for (let k = 0; k < 5; k++) box(x + 35, 41 + 5 * k, between(10, 29), 2, cream)
    box(x + 2, 67, 62, 4, '#d7474f')
    box(center - 19, 10, 38, 14, ink)
    box(center - 17, 12, 34, 10, red)
    const chars = ['100100100100111', '111010010010111', '101101101101010', '111100110100111']
    chars.forEach((bits, k) =>
      Array.from(bits).forEach((v, i) => {
        if (v === '1')
          box(center - 15 + k * 8 + 2 * (i % 3), 12 + Math.floor(i / 3) * 2, 2, 2, snow)
      })
    )
    for (let i = -5; i <= 5; i++) {
      const a = center + i * 9
      box(a, 85, 5, 20, '#394566')
      box(a, between(86, 101), 5, 3, i % 2 ? gold : '#78d5c9')
    }
    const mic = center - 54
    box(mic - 1, 65, 3, 29, gold)
    box(mic - 10, 93, 21, 4, mid)
    circle(mic, 49, 10, ink)
    circle(mic, 64, 10, ink)
    box(mic - 10, 48, 21, 16, ink)
    for (let j = 0; j < 7; j++) box(mic - 7, 44 + j * 4, 15, 2, snow)
    box(mic - 14, 53, 3, 17, '#b14a59')
    box(mic + 12, 53, 3, 17, '#b14a59')
    box(mic - 13, 69, 28, 4, '#b14a59')
    for (let i = center + 57; i < w - 4; i += 4) box(i, 102, 2, -between(5, 22), i % 3 ? red : gold)
  }
  function clock(x: number, y: number, r: number) {
    circle(x, y, r + 3, ink)
    circle(x, y, r + 1, '#c87941')
    circle(x, y, r, cream)
    for (let i = 0; i < 12; i++) {
      const a = (i * Math.PI) / 6
      box(x + Math.cos(a) * (r - 3), y + Math.sin(a) * (r - 3), 1, 2, mid)
    }
    const a = step * 0.7 - 1.53
    stroke(x, y, x + Math.cos(a) * (r - 5), y + Math.sin(a) * (r - 5), ink, 2)
    stroke(x, y, x - r * 0.38, y - r * 0.26, ink, 2)
    circle(x, y, 2, red)
  }
  if (id === 'museum') {
    const x = center - 66
    box(x, 40, 132, 51, ink)
    for (let j = 0; j < 6; j++) {
      const pos = x + 5 + j * 23
      box(pos, 40, 8, 50, '#cf8b78')
      box(pos, 41, 3, 49, cream)
      box(pos - 3, 86, 15, 5, '#ffc481')
      box(pos - 2, 44, 12, 5, cream)
    }
    box(center - 12, 60, 24, 30, '#913d52')
    circle(center, 60, 11, '#913d52')
    box(center, 55, 1, 35, gold)
    circle(center, 73, 2, cream)
    for (let j = 0; j < 4; j++)
      box(x - j * 4, 90 + j * 4, 132 + j * 8, 3, j % 2 ? '#ae6573' : cream)
    shape(
      [
        [x - 3, 42],
        [center, 10],
        [x + 135, 42]
      ],
      ink
    )
    shape(
      [
        [x + 9, 40],
        [center, 15],
        [x + 123, 40]
      ],
      '#a4565b'
    )
    stroke(x - 3, 42, center, 10, cream, 2)
    stroke(center, 10, x + 135, 42, cream, 2)
    box(x - 2, 40, 136, 4, cream)
    circle(center, 30, 8, ink)
    circle(center, 30, 5, gold)
    for (const z of [-48, 48]) {
      circle(center + z, 60, 15, '#ffc36328')
      box(center + z - 3, 56, 7, 10, gold)
    }
    person(center - 29 + step * 4, 100, '#405888', true)
  }
  if (id === 'clockwork') {
    const x = center
    box(x - 27, 26, 55, 70, near)
    box(x - 22, 22, 45, 74, mid)
    shape(
      [
        [x - 32, 25],
        [x, 1],
        [x + 33, 25]
      ],
      ink
    )
    box(x - 33, 24, 67, 4, gold)
    box(x - 27, 89, 55, 5, gold)
    clock(x, 51, 22)
    for (const i of [-12, 0, 12]) box(x + i - 2, 79, 5, 8, cream)
    for (const side of [-1, 1]) {
      const a = x + side * 50,
        b = 76
      for (let i = 0; i < 12; i++) {
        const angle = ((i + progress) * Math.PI) / 6
        stroke(
          a + Math.cos(angle) * 11,
          b + Math.sin(angle) * 11,
          a + Math.cos(angle) * 22,
          b + Math.sin(angle) * 22,
          '#da8647',
          5
        )
      }
      circle(a + 2, b + 2, 19, gold)
      circle(a + 2, b + 2, 16, near)
      circle(a + 2, b + 2, 10, '#cc6b40')
      circle(a + 2, b + 2, 6, ink)
      for (let i = 1; i < 10; i++) box(a + side * 33, 7 + i * 10, 3, 7, cream)
    }
    person(x - 19, 106, red)
  }
  if (id === 'orbit') {
    for (let i = 0; i < 3; i++)
      stroke(between(0, w), between(14, 60), between(0, w), between(14, 60), '#a492df55')
    circle(center, 319, 251, '#3a81c9')
    circle(center, 324, 251, '#70cfe2')
    circle(center, 332, 251, '#3475ae')
    for (let i = 0; i < 16; i++)
      box(center + between(-81, 80), between(88, 108), between(6, 30), 2, '#b3f8ea')
    const x = center - 16 + Math.round(progress * 30),
      y = 49
    for (const d of [-1, 1]) {
      box(x, y - 2, d * 60, 4, cream)
      const a = x + (d === 1 ? 14 : -56)
      box(a, y - 12, 44, 23, ink)
      for (let i = 0; i < 5; i++)
        for (let j = 0; j < 3; j++)
          box(a + 2 + i * 8, y - 10 + j * 7, 7, 5, (i + j) % 2 ? '#6c66c6' : '#4662af')
    }
    circle(x, y - 14, 11, ink)
    box(x - 11, y - 15, 23, 34, ink)
    circle(x, y - 14, 9, snow)
    box(x - 9, y - 15, 19, 32, '#a4b8d9')
    box(x - 8, y - 9, 17, 4, red)
    box(x - 9, y + 14, 19, 3, '#e88850')
    circle(x, y + 3, 6, ink)
    circle(x, y + 2, 4, '#3d7bbd')
    box(x - 3, y, 3, 2, snow)
    stroke(x, y - 23, x, y - 33, snow)
    circle(x, y - 34, 2, '#f97776')
    box(x - 21, y + 19, 13, 12, '#e69855')
    box(x - 16, y + 19, 3, 12, gold)
    box(x - 21, y + 24, 13, 2, gold)
  }
  if (won) {
    for (let j = 0; j < Math.round(w / 3); j++) {
      const x = between(0, w),
        y = between(0, 98)
      box(x, y, 2, between(1, 5), [gold, snow, '#f07762', '#8ae9d4'][j % 4])
    }
  }
}
