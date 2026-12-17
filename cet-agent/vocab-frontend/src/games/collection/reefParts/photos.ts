import { Brush, wave, sparkle } from './paint'
import { water, edge, detail, type Site } from './lagoon'
import { turtle, hidden, moon, shellPattern } from './turtle'

export type Frame = {
  advanced: boolean
  index: number
  selected: number[]
  order: number[]
  passed: boolean
  ending: boolean
}

export function viewfinder(b: Brush, w: number, h: number, locked = false) {
  const ink = locked ? '#a6ffb1' : '#eafffc'
  for (const x of [1, -1])
    for (const y of [1, -1]) {
      b.group(w / 2, h / 2, 1, () => {
        b.c.scale(x, y)
        b.line(
          [
            [w / 2 - 38, h / 2 - 15],
            [w / 2 - 15, h / 2 - 15],
            [w / 2 - 15, h / 2 - 35]
          ],
          ink,
          2.7
        )
      })
    }
}

export function camera(b: Brush, w: number, frame: Frame, t: number, focus: [number, number]) {
  const { index, selected, passed } = frame
  const lens = index === 2 ? selected[selected.length - 1] : undefined
  const mark = passed ? '#acffad' : '#fff8d6'
  viewfinder(b, w, 240, passed)
  const x = focus[0] * w,
    y = focus[1] * 240
  b.group(x, y, 1, () => {
    const size = passed ? 38 : 45 + wave(t * 2) * 1.5
    for (let i = 0; i < 4; i++) {
      b.c.rotate(Math.PI / 2)
      b.line(
        [
          [-size, -size + 12],
          [-size, -size],
          [-size + 12, -size]
        ],
        mark,
        2
      )
    }
  })
  b.box(25, 25, 74, 22, 5, '#09203e9e')
  b.oval(36, 36, 3.4, 3.4, passed ? '#aaff99' : '#ff725e')
  const name = passed
    ? 'SAVED'
    : index === 4
      ? 'BURST'
      : index === 3
        ? '1/500'
        : lens === undefined
          ? 'AF-C'
          : ['80°', '100°', '30 cm', '15 cm'][lens]
  b.label(name, 69, 36, 13, '#fff9d2')
  b.box(w - 76, 27, 39, 14, 3, '#082f4b66', mark, 1.5)
  b.fill(w - 36, 31, 3, 6, mark)
  for (let i = 0; i < 3; i++) b.fill(w - 72 + 8 * i, 30, 6, 8, mark)
  for (let i = -9; i <= 9; i++) {
    const x = w / 2 + i * 8
    b.fill(x, 212, i === 0 ? 2 : 1, i % 3 === 0 ? -9 : -5, mark)
  }
  b.group(w / 2 + (selected[selected.length - 1] ?? 1.5) * 14 - 21, 199, 1, () =>
    b.path('M-4 -5 H4 L0 1Z', '#ffe675')
  )
  if (passed)
    for (let i = 0; i < 4; i++)
      sparkle(b, w / 2 - 147 + i * 91, 66 + 61 * wave(i * 3.85), 6 + wave(t * 3 + i) * 2)
}

function shadow(b: Brush, w: number, id: number | undefined) {
  if (id === 0) {
    b.fill(0, 0, w, 240, '#fff49522')
    return
  }
  if (id === 3) {
    b.fill(0, 0, w, 240, '#071343a4')
    return
  }
  const boundary = id === undefined ? w * 0.82 : w * 0.5
  const size = 42
  const g = b.gradient(
    boundary - size,
    100,
    boundary + size,
    84,
    ...(id === 2 ? ['#071343b5', '#fffc9a22'] : ['#fffc9a22', '#071343b5'])
  )
  b.fill(0, 0, w, 240, g)
}

export function photo(b: Brush, w: number, frame: Frame, t: number, mini = false) {
  const { index, advanced, selected } = frame
  const last = selected[selected.length - 1]
  const site: Site =
    index === 2
      ? advanced
        ? 'arch'
        : 'grass'
      : index === 3
        ? advanced
          ? 'sand'
          : 'arch'
        : index === 4 || index === 5
          ? 'pier'
          : 'blue'
  water(b, w, site, t, mini)
  let x = w * 0.5
  const y = 115 + wave(t * 1.72) * 4
  let scale = Math.min(1.03, w / 294)
  let pattern = moon
  if (index === 0) {
    pattern = shellPattern(advanced, last)
    scale = mini ? Math.min(2.5, w / 160) : Math.min(1.09, w / 344)
    if (last === undefined) {
      b.group(w * 0.21, 85 + wave(t) * 8, 0.36, () => turtle(b, t, hidden))
      b.group(w * 0.82, 158 + wave(t + 2) * 6, 0.29, () => turtle(b, t + 2, hidden))
    }
  }
  if (index === 2) {
    scale = last === undefined ? 0.68 : [0.82, 0.55, 1.39, 1.91][last]
    if (mini) scale = 0.62
    if (advanced && last === 1 && !mini) {
      for (const px of [w * 0.1, w * 0.9]) {
        b.line(
          [
            [px, 181],
            [px, 92]
          ],
          '#19475e',
          4
        )
        b.group(px, 92, 1, () => b.path('M0 0 L32 11 0 23Z', '#ff913d'))
      }
    }
  }
  if (index === 4) {
    const landmark = last
    if (landmark === undefined) {
      detail(b, 3, w * 0.19, 0.94)
      detail(b, 1, w * 0.77, 0.98)
    } else {
      detail(b, landmark, w * 0.56, mini ? 0.99 : 1.09)
    }
    x = w * 0.38
    if (!mini && last !== undefined) x = w * (0.32 + (selected.length - 1) * 0.135)
    scale = mini ? 0.63 : 0.84
    if (!frame.passed) pattern = hidden
  }
  if (index === 5) {
    detail(b, advanced ? 3 : 0, w * 0.76, 0.86)
    if (!advanced && !selected.includes(3)) {
      b.group(
        w * 0.74,
        184,
        1,
        () => {
          b.path('M-15 -19 L15 -19 11 19 -11 19Z', '#e7f6eb', '#377686', 2)
          b.fill(-13, -8, 26, 11, '#ff8a6c')
          b.oval(0, -19, 16, 4, '#95c6c8', '#ecfaff', 2)
        },
        1.1
      )
    }
    x = w * 0.43
    scale = 0.99
  }
  b.group(
    x + wave(t * 0.66) * 9,
    y,
    scale,
    () => turtle(b, t, pattern, index === 5 && !advanced && selected.includes(1)),
    -0.092 + wave(t * 0.94) * 0.044
  )
  if (index === 3) shadow(b, w, last)
  edge(b, w, t, mini)
  if (index === 5 && selected.includes(2)) {
    b.fill(0, 0, w, 240, advanced ? b.sky(240, '#f5f6bb00', '#f5ffea5d') : '#f6ffef45')
  }
}

export function exhibitShot(b: Brush, frame: Frame, id: number, w: number) {
  const advanced = frame.advanced
  if (id === 0) photo(b, w, { ...frame, index: 2, selected: [] }, 0, true)
  else if (id === 1) photo(b, w, { ...frame, index: 3, selected: [advanced ? 2 : 1] }, 0, true)
  else photo(b, w, { ...frame, index: 4, selected: [advanced ? 3 : 0], passed: true }, 0, true)
}

export function lens(b: Brush, w: number, id: number) {
  const wide = id < 2
  b.fill(0, 0, w, 240, b.sky(240, '#203d51', '#142338'))
  for (let i = 0; i < w; i += 24) for (let j = 0; j < 240; j += 24) b.oval(i, j, 4, 4, '#0a192a')
  b.group(w / 2, 125, 1, () => {
    b.oval(-2, 19, 119, 93, '#081424')
    const length = wide ? 27 : 67
    const r = wide ? 96 : 79
    b.group(
      -length / 2,
      -8,
      1,
      () => {
        b.oval(
          length,
          0,
          r * 0.86,
          r,
          b.gradient(length, -r, length, r, '#98bdc3', '#203952', '#08101f')
        )
        b.fill(
          0,
          -r,
          length,
          r * 2,
          b.gradient(0, -r, 0, r, '#b0d9d1', '#4e6884', '#263d54', '#050f24')
        )
        for (let i = 0; i < length; i += 6) b.oval(i, 0, r * 0.84, r, 'transparent', '#101e32bb', 2)
        b.oval(
          length * 0.68,
          0,
          r * 0.85,
          r,
          b.gradient(0, -r, 0, r, '#ede7bb', '#435976', '#1a273b'),
          wide ? '#ffc866' : '#67ebc7',
          5
        )
        b.oval(
          0,
          0,
          r * 0.85,
          r,
          b.gradient(0, -r, 0, r, '#7c96ac', '#182538', '#070f23'),
          '#aecdd8',
          2
        )
        b.c.scale(0.86, 1)
        b.oval(0, 0, r - 8, r - 8, '#102033', '#5f7888', 2)
        for (let i = 0; i < 72; i++) {
          b.c.rotate(Math.PI / 36)
          b.fill(r - 15, -1, 5, 2, '#5c7791')
        }
        const glass = r * (id % 2 ? 0.78 : 0.68)
        b.oval(
          0,
          0,
          glass,
          glass,
          b.gradient(0, -glass, 0, glass, '#66f7dd', '#2b5688', '#111a46', '#8178ce'),
          '#061023',
          4
        )
        b.oval(0, 0, glass * 0.78, glass * 0.78, '#0e2144', '#a5e5dc75', 2)
        b.oval(0, 0, glass * 0.45, glass * 0.45, '#050b22', '#418093', 2)
        b.oval(
          -glass * 0.29,
          -glass * 0.4,
          glass * 0.52,
          glass * 0.26,
          '#d4fffb94',
          undefined,
          0,
          -0.64
        )
        b.oval(
          glass * 0.32,
          glass * 0.43,
          glass * 0.32,
          glass * 0.1,
          '#8cfff1aa',
          undefined,
          0,
          -0.58
        )
        b.oval(10, -6, 6, 6, '#e7ffff')
      },
      -0.15
    )
  })
  b.box(w - 94, 181, 81, 41, 8, '#081527db', '#567790', 2)
  b.label(['80°', '100°', '30cm', '15cm'][id], w - 54, 202, 24, wide ? '#ffc866' : '#72ebdb')
}
