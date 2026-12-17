import { Brush, scatter, wave, type Point } from './paint'

export type Site = 'blue' | 'arch' | 'sand' | 'grass' | 'pier'
export const sites: Site[] = ['arch', 'sand', 'grass', 'pier']

function coral(b: Brush, time: number, light: boolean) {
  const stem = light ? '#fc7158' : '#a06dad'
  const tip = light ? '#ffe1a3' : '#eba1cd'
  function branch(x: number, y: number, length: number, angle: number, level: number) {
    const endX = x + Math.sin(angle) * length
    const endY = y - Math.cos(angle) * length
    const line: Point[] = [
      [x, y],
      [x + (endX - x) * 0.46 + 2, y + (endY - y) * 0.44],
      [endX, endY]
    ]
    b.line(line, stem, level * 2 + 3)
    b.line(
      line.map(([u, v]) => [u - 1, v - 1]),
      tip,
      1.6
    )
    if (level === 0) {
      b.oval(endX, endY, 2.2, 2.2, tip)
      return
    }
    branch(endX, endY, length * 0.75, angle * 0.72 - 0.5 + 0.12 * wave(time + y), level - 1)
    branch(endX, endY, length * 0.83, angle * 0.78 + 0.58 + 0.1 * wave(time + x), level - 1)
  }
  branch(0, 0, 31, -0.14, 3)
  branch(1, 0, 25, 0.64, 2)
}

function grass(b: Brush, x: number, y: number, size: number, time: number, dark = false) {
  b.group(x, y, size, () => {
    for (let i = -3; i <= 3; i++) {
      const height = 56 + 26 * wave(i * 7.4 + x) + i * 6
      const sway = wave(i + x + time) * 6
      b.group(
        i * 4,
        0,
        height / 80,
        () => {
          b.c.beginPath()
          b.c.moveTo(-5, 1)
          b.c.bezierCurveTo(-20, -28, 8 + sway, -45, sway, -96)
          b.c.bezierCurveTo(25 + sway, -53, 0, -44, 6, 1)
          b.c.fillStyle = dark
            ? '#07535e'
            : b.gradient(0, -87, 0, 0, i % 2 ? '#78da88' : '#b4e079', '#118e72', '#096273')
          b.c.fill()
        },
        i * 0.16
      )
    }
  })
}

function rock(b: Brush, x: number, y: number, size: number, far: boolean) {
  b.group(x, y, size, () => {
    b.path(
      'M-64 10 Q-70 -20 -45 -23 Q-24 -57 15 -48 L47 -39 Q72 -24 72 12Z',
      far ? '#146c75' : '#0b3c56'
    )
    b.path(
      'M-65 -6 Q-41 -41 -7 -35 L27 -21 64 -20 Q53 -46 18 -46 Q-30 -64 -65 -6Z',
      far ? '#359789' : '#165e6d'
    )
    b.path('M-26 -40 Q14 -60 47 -35 Q17 -45 -26 -40Z', far ? '#91d19f' : '#36867c')
    b.oval(-27, -22, 4, 3, '#0a495e')
    b.oval(-13, -18, 6, 4, '#0a495e')
  })
}

function fish(b: Brush, x: number, y: number, k: number, time: number) {
  b.group(
    x,
    y,
    k,
    () => {
      b.path('M-10 0 L-22 -9 Q-16 0 -22 9Z', '#ffab47')
      b.oval(0, 0, 15, 7, b.gradient(0, -6, 0, 7, '#fff8a1', '#ffab37', '#f46a36'))
      b.path('M0 -6 Q-3 0 0 7 M-7 -5 Q-9 0 -7 6', undefined, '#fffbcb', 2.5)
      b.oval(9, -1, 2, 2, '#164757')
    },
    wave(x + time * 0.2) * 0.07
  )
}

function arch(b: Brush, x: number, k: number) {
  b.group(x, 188, k, () => {
    b.path(
      'M-193 8 Q-184 -28 -172 -57 L-150 -133 -130 -140 -96 -169 -61 -160 -18 -180 24 -173 57 -151 94 -155 113 -124 142 -117 153 -86 175 -62 194 10 122 10 Q100 -32 111 -67 L92 -94 54 -104 32 -123 -21 -121 -65 -94 -86 -94 -100 -64 -113 -46 -125 11Z',
      b.gradient(0, -168, 0, 12, '#6ce2b9', '#258c83', '#114863', '#206474')
    )
    b.path(
      'M-171 -44 L-149 -121 -115 -124 -91 -147 -42 -141 -13 -163 15 -162 73 -127 96 -136 130 -96 164 -32 134 -42 116 -80 80 -99 53 -115 -21 -121 -71 -92 -108 -74 -140 -11Z',
      '#15647a'
    )
    b.path(
      'M-142 -11 L-123 -74 -80 -101 -39 -117 -11 -133 34 -130 64 -113 113 -85 131 -23 123 -12 109 -65 92 -94 54 -104 32 -123 -21 -120 -65 -94 -86 -94 -101 -64 -113 -46 -124 12Z',
      '#0c4961'
    )
    b.path(
      'M-132 -114 L-119 -91 -145 -70Z M51 -137 L85 -135 92 -113Z M-13 -164 L-3 -144 -50 -144Z',
      '#36998e'
    )
    for (let i = 0; i < 7; i++)
      b.oval(-141 + scatter(i) * 22, -93 + i * 11, 3 + (i % 2), 3, '#3a9a94')
    rock(b, -152, 8, 0.75, true)
    rock(b, 151, 11, 0.8, true)
  })
}

function pier(b: Brush, w: number) {
  for (let i = 0; i < 6; i++) {
    const x = w / 2 + (i - 2.5) * w * 0.285
    b.group(x, 0, 1, () => {
      b.path(
        'M-15 -10 L12 -10 25 197 0 192Z',
        b.gradient(-6, 0, 27, 0, '#216677', '#17546b', '#147485')
      )
      b.line(
        [
          [5, 50],
          [10, 143]
        ],
        '#2c8892',
        2
      )
      b.line(
        [
          [-8, 74],
          [14, 74]
        ],
        '#82ad88',
        5
      )
    })
  }
  b.fill(0, 0, w, 17, '#103856')
  for (let i = 0; i < w; i += 45) b.fill(i, 1, 40, 24, '#154a5c')
  b.group(0, 0, 1, () => {
    b.c.scale(w / 600, 1)
    b.path('M90 0 L231 0 90 111Z M370 0 L534 0 514 103Z', '#164659')
    b.path('M92 0 L200 0 91 80Z M395 0 L528 0 518 86Z', '#32a6a7')
  })
}

export function detail(b: Brush, id: number, x: number, scale: number) {
  b.group(x, 182, scale, () => {
    if (id === 0) {
      for (let i = 0; i < 5; i++) {
        b.fill(-72 + i * 18, -32 * i - 24, 121, 35, '#31596c')
        b.fill(-76 + i * 18, -32 * i - 28, 128, 9, '#c1d5ae')
        b.fill(-75 + i * 18, -32 * i - 19, 128, 6, '#678b89')
      }
      b.line(
        [
          [-56, -9],
          [-56, -80],
          [16, -207]
        ],
        '#f1c990',
        6
      )
    } else if (id === 1) {
      b.fill(-26, -230, 52, 237, b.gradient(-25, 0, 26, 0, '#469587', '#68494b', '#2a3a4b'))
      for (let j = 0; j < 6; j++)
        b.line(
          [
            [-22 + 7 * j, -208],
            [-20 + 7 * j, -173],
            [-23 + 7 * j, -104],
            [-18 + 7 * j, -56]
          ],
          '#325261',
          2
        )
      for (let i = 0; i < 4; i++)
        b.line(
          [
            [-29, -105 + i * 9],
            [29, -97 + i * 9]
          ],
          i % 2 ? '#eba861' : '#ffd680',
          8
        )
      for (let i = 0; i < 14; i++)
        b.oval(-21 + 39 * scatter(i), -11 - 41 * scatter(-i), 3.5, 4.5, '#88c18a', '#e0e595', 1.5)
    } else if (id === 2) {
      b.group(
        0,
        -69,
        1,
        () => {
          b.oval(0, -69, 13, 13, 'transparent', '#f7bd77', 7)
          b.path(
            'M-6 -55 H6 V-37 H33 V-25 H6 V47 Q42 36 45 12 L31 13 54 -9 68 22 57 18 Q51 54 0 66 Q-51 54 -57 18 L-68 22 -54 -9 -31 13 -45 12 Q-42 36 -6 47 V-25 H-33 V-37 H-6Z',
            '#ffbb71',
            '#814f44',
            2
          )
          b.line(
            [
              [0, -26],
              [0, 39]
            ],
            '#ffeec4',
            2
          )
        },
        0.24
      )
    } else {
      const rope =
        'M-93 -240 Q-45 -70 19 -87 Q66 -99 38 -127 C3 -151 -17 -65 41 -45 Q74 -39 86 -110 L109 -239'
      b.path(rope, undefined, '#855c4d', 16)
      b.path(rope, undefined, '#e2954b', 13)
      b.c.setLineDash([4, 7])
      b.path(rope, undefined, '#ffdf9b', 11)
      b.c.setLineDash([])
    }
  })
}

export function water(b: Brush, w: number, site: Site, t: number, mini = false) {
  const sand = site === 'sand'
  const dusk = site === 'pier'
  b.fill(
    0,
    0,
    w,
    240,
    sand
      ? b.sky(220, '#a9ffee', '#22ccd3', '#086993')
      : dusk
        ? b.sky(245, '#255c7b', '#339ba4', '#155075', '#092748')
        : b.sky(240, '#56e2db', '#13abc3', '#086b95', '#073962')
  )
  b.glow(w * 0.44, 0, 220, '#c1ffdace', '#80ffff00')
  for (let i = 0; i < w / 38; i++) {
    const x = i * 43 + wave(i + t * 0.45) * 15 - 60
    const span = 10 + 47 * scatter(i)
    b.group(x, -5, 1, () => {
      b.c.beginPath()
      b.c.moveTo(0, 0)
      b.c.lineTo(span, 0)
      b.c.lineTo(span * 1.4 + 80, 221)
      b.c.lineTo(75, 221)
      b.c.fillStyle = b.sky(221, '#eeffcb42', '#c9ffff00')
      b.c.fill()
    })
  }
  for (let i = 0; i < w * 0.144; i++)
    b.oval(
      scatter(i) * w,
      2 + scatter(i + 29) * 15,
      5 + 24 * scatter(i + 3) + 3 * wave(t + i),
      1.1,
      '#e0fff38f'
    )
  for (let i = 0; i < w / 28 + 2; i++) {
    const size = 29 + 79 * scatter(i)
    b.oval(i * 31, 203 - size / 3, 42, size, '#15739065')
  }
  b.group(0, 0, 1, () => {
    b.c.scale(w / 550, 1)
    b.path(
      'M0 155 Q162 199 333 169 Q466 141 550 164 V240 H0Z',
      sand
        ? b.gradient(0, 162, 0, 240, '#ffe4ac', '#86d7bd', '#287f94')
        : b.gradient(0, 162, 0, 243, '#65c9bd', '#238c9f', '#134365')
    )
    b.path(
      'M0 172 C190 221 397 148 550 176 Q435 178 330 191 Q129 210 0 172Z M126 206 Q240 218 375 197 Q255 225 126 206Z',
      sand ? '#fff2bd99' : '#b6ffce5e'
    )
  })
  if (site === 'arch') arch(b, w / 2, Math.min(w / 385, 1))
  if (dusk) pier(b, w)
  if (site === 'grass')
    for (let i = 0; i < w / 37 + 1; i++)
      grass(b, i * 40, 192 + scatter(i) * 23, 0.76 + scatter(i) * 0.67, t)
  if (sand) {
    for (let i = 0; i < w / 20; i++)
      b.oval(scatter(i) * w, 176 + scatter(i + 3) * 44, 3 + 5 * scatter(i), 2, '#7a9f88')
    b.path('M0 0 H184 Q155 35 23 32Z', '#1b5d71')
  }
  if (!mini) {
    for (let i = 0; i < 12; i++) {
      const offset = ((w * 0.85 + i * 30 + t * 15) % (w + 80)) - 40
      fish(b, offset, 53 + scatter(i) * 65 + wave(t + i) * 5, 0.51 + scatter(i) * 0.28, t)
    }
    for (let i = 0; i < 42; i++)
      b.oval(
        scatter(19 + i) * w,
        (i * 37.3 + 240 - ((t * 1.3) % 240)) % 240,
        0.6 + scatter(i) * 1.4,
        0.8 + scatter(i),
        '#e9ffdb9c'
      )
  }
}

export function edge(b: Brush, w: number, t: number, mini = false) {
  for (let side = 0; side <= 1; side++) {
    const extent = Math.min(1, w / 600) * (mini ? 0.72 : 1)
    b.group(side * w, 240, extent, () => {
      if (side) b.c.scale(-1, 1)
      grass(b, 39, -27, 1.5, t)
      rock(b, 25, -20, 1.3, true)
      if (!mini) b.group(113, -15, 0.91, () => coral(b, t + side, !side))
      b.group(37, -34, 1.43, () => coral(b, t, !!side))
      grass(b, 66, -8, 0.76, t + side, true)
      rock(b, 23, 2, 1.24, false)
      rock(b, 111, 11, 0.66, false)
      b.group(
        100,
        -12,
        1,
        () =>
          b.path(
            'M0 -13 L5 -4 15 -5 7 2 10 11 0 6 -11 12 -7 2 -15 -5 -5 -4Z',
            '#ff9a4e',
            '#ffcf76',
            1.3
          ),
        side ? 0.6 : 0
      )
    })
    if (!mini)
      for (let j = 0; j < 7; j++) {
        const x = (side ? w * 0.85 : w * 0.14) + wave(t + j * 3) * 12 + scatter(j) * 25
        const y = 201 - ((j * 33 + t * (9 + j * 0.85) + side * 45) % 217)
        const r = 2 + scatter(j) * 4
        b.oval(x, y, r, r, '#aef7ff27', '#effff8a7', 1)
        b.oval(x - 1, y - r * 0.61, r * 0.45, 0.8, '#eafffe')
      }
  }
}
