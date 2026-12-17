import { Brush, type Point, scatter, wave, sparkle } from './paint'
import { sites, edge, water } from './lagoon'
import { turtle, moon, emblem } from './turtle'
import { camera, photo, exhibitShot, lens, type Frame } from './photos'

function inset(
  b: Brush,
  x: number,
  y: number,
  w: number,
  h: number,
  draw: (innerWidth: number) => void
) {
  b.group(x, y, h / 240, () => {
    const width = (w * 240) / h
    b.c.beginPath()
    b.c.rect(0, 0, width, 240)
    b.c.clip()
    draw(width)
  })
}

export function preview(b: Brush, w: number, frame: Frame, id: number) {
  if (frame.index === 1) {
    water(b, w, sites[id], 0, true)
    edge(b, w, 0, true)
  } else if (frame.index === 2) lens(b, w, id)
  else if (frame.index === 6) exhibitShot(b, frame, id, w)
  else
    photo(
      b,
      w,
      { ...frame, selected: [id], passed: frame.passed && frame.selected.includes(id) },
      0,
      true
    )
}

function chart(b: Brush, w: number, frame: Frame, t: number) {
  b.fill(0, 0, w, 240, b.sky(240, '#16496a', '#043049', '#11213c'))
  for (let x = (w / 2) % 38; x < w; x += 38) b.fill(x, 0, 1, 240, '#8de7f623')
  for (let y = 6; y < 240; y += 38) b.fill(0, y, w, 1, '#8de7f623')
  for (let i = 0; i < 4; i++) {
    b.group(i % 2 ? w : 0, i < 2 ? 0 : 240, 1, () => {
      for (let j = 0; j < 5; j++) {
        b.oval(
          0,
          0,
          71 + j * 23,
          36 + j * 10,
          j === 0 ? '#176963' : 'transparent',
          '#68bda885',
          1.2,
          i * 0.8
        )
      }
    })
  }
  const locations: Point[] = [
    [0.155, 141],
    [0.38, 63],
    [0.63, 149],
    [0.86, 71]
  ]
  const point = (id: number): Point => [locations[id][0] * w, locations[id][1]]
  const r = Math.min(w / 10.5, 55)
  const route: Point[] = [[w * 0.065, 218], ...frame.selected.map(point)]
  b.c.setLineDash([8, 7])
  b.c.lineDashOffset = -t * 6
  b.line(route, '#ffdf79', 4)
  b.c.setLineDash([])
  b.group(w * 0.065, 218, 0.72, () => b.path('M0 -17 L11 13 0 6 -11 13 Z', '#fff1c6'), 0.54)
  for (const id of frame.order) {
    const [x, y] = point(id)
    const n = frame.selected.indexOf(id)
    const ink = n < 0 ? '#64bfca' : frame.passed ? '#8dffb2' : '#ffdc72'
    b.group(x, y, 1, () => {
      b.oval(0, 0, r + 4, r + 4, '#143859', ink, 2.5)
      b.oval(0, 0, r, r, '#163656')
      b.c.clip()
      inset(b, -r, -r, 2 * r, 2 * r, (width) => preview(b, width, frame, id))
    })
    if (n >= 0) {
      b.oval(-0.76 * r + x, y - r * 0.8, 14, 14, ink, '#10354a', 2)
      b.label(String(n + 1), -0.76 * r + x, y - r * 0.8, 17, '#092741')
    }
    b.box(x - 32, y + r + 7, 64, 21, 5, '#06233ee6')
    b.label(['石拱门', '浅沙洲', '海草床', '旧栈桥'][id], x, y + r + 18, 14, '#ebfff3')
  }
  const [x, y] = route[route.length - 1]
  b.group(
    x + (x > w * 0.75 ? -1 : 1) * (r + 6),
    y - 11 + wave(t * 2) * 3,
    0.21,
    () => turtle(b, t, moon),
    -0.2
  )
}

export function retouch(b: Brush, w: number, frame: Frame) {
  const { advanced, selected } = frame
  const crop = selected.includes(0)
  const caption = advanced && selected.includes(3)
  const angle = advanced && selected.includes(1) ? 0 : -0.043
  const width = Math.min(w * 0.76, 380)
  const height = width * 0.47
  b.group(
    w * 0.5,
    120,
    1,
    () => {
      b.box(-width / 2 - 10, -height / 2 - 4, width + 26, height + 27, 2, '#1b112894')
      b.box(-width / 2 - 9, -height / 2 - 9, width + 18, height + 29, 2, '#fff6dc')
      inset(b, -width / 2, -height / 2, width, height, (inner) => {
        const scale = crop ? 1.25 : 1
        b.group(((1 - scale) * inner) / 2, (1 - scale) * 120, scale, () =>
          photo(b, inner, frame, 0, true)
        )
      })
      if (caption) b.label('CRESCENT REEF   /   03', 0, height / 2 + 10, 12, '#274a59')
    },
    angle
  )
}

function studio(b: Brush, w: number, frame: Frame, t: number) {
  b.fill(0, 0, w, 240, b.sky(240, '#210f27', '#5b233d', '#291832'))
  for (let i = 0; i < w; i += 49) b.fill(i, 0, 2, 240, '#f98d6520')
  for (let i = 0; i < 2; i++) {
    const x = i ? w * 0.86 : w * 0.14
    b.glow(x, 55, 171, '#ff7849ac', '#fa423600')
    b.fill(x - 2, 0, 4, 47, '#24152d')
    b.oval(x, 50, 10, 12, '#ffc781')
    b.group(x, 43, 1, () => b.path('M-9 -19 H9 L26 3 H-26Z', '#44162a', '#ff8144', 1.4))
    b.group(
      i ? w : 0,
      151,
      0.7,
      () => {
        if (i) b.c.scale(-1, 1)
        b.box(-44, -72, 166, 147, 3, '#f6b079')
        inset(b, -39, -66, 154, 118, (width) => exhibitShot(b, frame, i, width))
        b.fill(-39, -66, 154, 118, '#8d253657')
      },
      i ? -0.17 : 0.17
    )
  }
  retouch(b, w, frame)
  b.line(
    [
      [0, 9],
      [w * 0.5, 24],
      [w, 9]
    ],
    '#d3865b',
    1.8
  )
  for (const dir of [-1, 1]) {
    const x = w / 2 + dir * Math.min(w * 0.21, 122)
    b.box(
      x - 5,
      16,
      10,
      Math.max(20, 115 - Math.min(w * 0.76, 380) * 0.235),
      2,
      '#dca164',
      '#874252',
      1
    )
    b.fill(x - 3, 19, 6, 5, '#e9d498')
  }
  if (frame.passed) {
    b.group(
      w * 0.78,
      182,
      1,
      () => {
        b.oval(0, 0, 29, 29, '#fff4ca', '#bd4234', 4)
        b.oval(0, 0, 24, 24, 'transparent', '#bd4234', 1)
        b.line(
          [
            [-11, 0],
            [-3, 9],
            [13, -9]
          ],
          '#bd4234',
          6
        )
      },
      -0.29
    )
    sparkle(b, w * 0.78 + 22, 151, 8 + wave(t) * 2)
  }
}

function exhibit(b: Brush, w: number, frame: Frame, t: number) {
  b.fill(0, 0, w, 240, b.sky(220, '#1b1a50', '#79508b', '#f08976', '#ffd492'))
  b.oval(w * 0.8, 112, 39, 39, '#ffe795')
  b.glow(w * 0.8, 112, 96, '#ffe593b2', '#ffa24700')
  b.fill(0, 139, w, 101, b.gradient(0, 139, 0, 240, '#58759b', '#213660'))
  for (let i = 0; i < w * 0.19; i++)
    b.oval(
      scatter(i) * w,
      146 + scatter(i + 12) * 93,
      4 + 12 * scatter(i + 15) + wave(t + i) * 2,
      1,
      '#ffa481a3'
    )
  for (let i = 0; i < 8; i++) b.fill((i * w) / 7 - 6, 169, 12, 79, '#231c39')
  b.fill(0, 192, w, 11, '#2f2241')
  b.fill(0, 191, w, 3, '#bc7464')
  const space = Math.min(w * 0.302, 252)
  const width = Math.min(space * 0.9, frame.ending ? 183 : 227)
  const height = Math.min(width * 0.62, frame.ending ? 94 : 132)
  const printY = frame.ending ? 86 : 123
  // When revisiting the ending from an earlier stage, only that stage's choices are in scope.
  const prints = frame.index === 6 ? frame.selected : [0, 1, 2]
  b.line(
    [
      [0, 29],
      [w * 0.5, 43],
      [w, 29]
    ],
    '#261433',
    2
  )
  for (let i = 0; i < 3; i++) {
    const x = w / 2 + (i - 1) * space
    b.group(
      x,
      printY,
      1,
      () => {
        b.box(-width / 2 + 3, -height / 2 + 6, width, height, 3, '#27163377')
        b.box(-width / 2, -height / 2, width, height, 2, '#fff5d7')
        const id = prints[i]
        if (id === undefined) {
          b.fill(-width / 2 + 5, -height / 2 + 5, width - 10, height - 12, '#644669')
          b.label(String(i + 1).padStart(2, '0'), 0, 0, 24, '#ffdaa4')
        } else
          inset(b, -width / 2 + 5, -height / 2 + 5, width - 10, height - 13, (inner) =>
            exhibitShot(b, frame, id, inner)
          )
      },
      0.023 * wave(i * 3.9 + t * 0.85)
    )
    b.fill(x - 4, 35, 8, printY - 26 - height * 0.5, '#c78258')
    b.fill(x - 4, 38, 8, 5, '#fdd391')
  }
  const n = Math.floor(w / 48)
  for (let i = 0; i <= n; i++) {
    const x = ((i + 0.5) * w) / (n + 1)
    const y = 11 + 16 * wave((x / w) * Math.PI)
    b.line(
      [
        [x, 0],
        [x, y]
      ],
      '#1f1f39',
      1.8
    )
    b.oval(x, y + 4, 4, 5, '#fff1b5')
    b.glow(x, y + 3, 16 + wave(t + i) * 4, '#ffe482cc', '#ffa14600')
  }
  if (frame.passed || frame.ending) {
    for (let i = 0; i < 22; i++)
      sparkle(b, w * scatter(i), 22 + 200 * scatter(i + 88), 4 + wave(i + t * 2) * 2)
    const scale = frame.ending ? 0.86 : 0.53
    b.group(w * 0.5, frame.ending ? 178 : 195, scale, () => {
      b.path('M-36 19 L-43 65 -22 53 -14 68 0 29 18 67 25 52 44 65 35 19Z', '#dd4d50', '#ff9580', 2)
      b.oval(
        0,
        0,
        43,
        43,
        b.gradient(-44, -45, 41, 40, '#fff7b8', '#efbd57', '#bd753e', '#fff4a2'),
        '#fcdc83',
        3
      )
      b.oval(0, 0, 35, 35, '#237877', '#fff498', 3.5)
      b.group(0, -2, 1.25, () => emblem(b, moon))
      sparkle(b, 28, -33, 8 + wave(t) * 3)
    })
  }
}

export function scene(b: Brush, w: number, frame: Frame, t: number, focus: [number, number]) {
  if (frame.ending || frame.index === 6) exhibit(b, w, frame, t)
  else if (frame.index === 5) studio(b, w, frame, t)
  else if (frame.index === 1) chart(b, w, frame, t)
  else {
    photo(b, w, frame, t)
    camera(b, w, frame, t, focus)
  }
}
