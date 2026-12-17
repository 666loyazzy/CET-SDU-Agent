import { Brush, wave, type Point } from './paint'

export type Mark = 'unknown' | 'crescent' | 'broken' | 'star'
type Pattern = { mark: Mark; dots: number }
export const moon: Pattern = { mark: 'crescent', dots: 1 }
export const hidden: Pattern = { mark: 'unknown', dots: 0 }

export function shellPattern(advanced: boolean, id: number | undefined): Pattern {
  if (id === undefined) return hidden
  if (advanced) return { mark: id % 2 ? 'broken' : 'crescent', dots: id < 2 ? 1 : 0 }
  return { mark: id === 1 ? 'star' : 'crescent', dots: [2, 1, 1, 0][id] }
}

export function emblem(b: Brush, { mark, dots }: Pattern) {
  if (mark === 'unknown') return
  if (mark === 'star')
    b.path('M0 -21 L5 -9 18 -8 8 1 11 14 0 7 -11 14 -8 1 -18 -8 -5 -9 Z', '#ffffed')
  else {
    b.path('M6 -20 C-15 -14 -8 12 11 9 C-5 24 -26 4 -16 -12 Q-9 -22 6 -20', '#ffffed')
    if (mark === 'broken') {
      b.line(
        [
          [-17, -17],
          [-7, -11]
        ],
        '#11423d',
        4.5
      )
      b.line(
        [
          [-17, 10],
          [-4, 3]
        ],
        '#11423d',
        4.5
      )
    }
  }
  for (let i = 0; i < dots; i++)
    b.oval(dots === 2 ? i * 14 - 7 : 0, 21, 5, 5, '#061d25', '#afcc89', 1)
}

const plates = [
  ['M-97 4 L-77 -17 -65 -6 -70 11 -85 14 Z', '#4d8961'],
  ['M-74 -20 L-58 -36 -43 -40 -46 -20 -62 -9 Z', '#73ac64'],
  ['M-42 -41 Q-14 -53 11 -45 L3 -32 -24 -25 -43 -24 Z', '#92bf66'],
  ['M9 -32 L16 -44 Q42 -37 54 -24 L38 -15 Z', '#78a855'],
  ['M-60 -4 L-42 -18 -31 -15 -35 14 -51 20 -66 11 Z', '#266857'],
  ['M-27 -18 L3 -28 26 -19 23 8 6 21 -28 14 Z', '#205c48'],
  ['M31 -18 L54 -19 64 -4 49 11 28 8 Z', '#397b50'],
  ['M-46 22 L-32 17 -9 22 -15 29 -41 27 Z', '#135358'],
  ['M-6 28 L10 24 25 13 40 15 23 26 Z', '#146355']
] as const

const speckles: Point[] = [
  [-3, 0],
  [6, 1],
  [13, 5],
  [11, 12],
  [22, 8],
  [28, 12],
  [19, 18],
  [37, 14],
  [31, 23],
  [47, 20],
  [46, 29],
  [56, 22],
  [58, 33],
  [65, 29]
]
function fin(b: Brush) {
  b.path(
    'M-8 -3 Q8 -12 35 1 Q69 13 86 46 Q88 53 78 50 C35 43 6 29 -8 12 Z',
    b.gradient(7, -7, 1, 35, '#a2d56a', '#4cb37e', '#147478'),
    '#0c5151',
    2
  )
  b.path('M-3 10 Q27 39 82 48 Q31 41 -3 20Z', '#deea94')
  speckles.forEach(([x, y], i) => b.oval(x, y, 3 + (i % 2), 2.2, '#0d5d59', undefined, 0, 0.5))
}

// The two fins are articulated independently; the head always faces the right edge.
export function turtle(b: Brush, time: number, pattern: Pattern, recolor = false) {
  const beat = wave(time * 1.8)
  b.group(
    49,
    -15,
    0.82,
    () => {
      b.c.scale(1, -1)
      fin(b)
    },
    -0.35 + beat * 0.35
  )
  b.path('M-71 6 Q-98 6 -119 2 L-104 13 Q-122 17 -123 36 Q-93 34 -68 20Z', '#3d9b78', '#0c505a', 2)
  b.path('M-77 11 Q-93 21 -112 26 L-102 36 Q-84 42 -60 24Z', '#69b974', '#0c505a', 2)
  b.path(
    'M-90 11 Q-46 65 65 18 L70 1Z',
    b.gradient(0, 5, 0, 35, '#bcdf8a', '#79c696', '#478f79'),
    '#175561',
    2
  )
  b.path(
    'M40 8 Q68 2 84 -18 Q106 -44 131 -19 Q140 -9 134 2 Q132 16 110 15 Q97 15 77 23 Q65 27 47 21Z',
    b.gradient(0, -28, 0, 21, '#e5eb8d', '#8cd471', '#54a97c'),
    '#115855',
    2.3
  )
  b.path('M65 24 Q88 10 103 6 Q126 6 135 -4 Q132 15 111 15 Q94 15 76 23Z', '#e9eeae')
  b.path('M111 2 Q123 7 134 -2', undefined, '#244c45', 2)
  b.path('M89 -21 Q101 -32 118 -26', undefined, '#f3fdac', 3)
  b.oval(130, -11, 1.5, 1.2, '#275349')
  ;(
    [
      [74, 4],
      [80, -4],
      [87, -13],
      [92, -20],
      [90, -3],
      [83, 5],
      [96, 2],
      [103, 0]
    ] as Point[]
  ).forEach(([x, y], i) => b.oval(x, y, 2.8 - i * 0.14, 2.1, '#247c61'))
  const eyeOpen = time === 0 || time % 6 < 5.8
  if (eyeOpen) {
    b.oval(111, -13, 10, 10, '#daf58c')
    b.oval(112, -13, 8.5, 8.5, '#0a3146', '#315f49', 1)
    b.oval(114, -16, 3, 3, 'white')
    b.oval(109, -9, 1.3, 1.3, '#69d8c1')
  } else b.path('M103 -12 Q112 -5 120 -12', undefined, '#133c46', 2.5)
  const shell = 'M-99 0 Q-74 -47 -13 -55 Q47 -61 72 -8 Q80 12 45 24 Q-28 55 -101 13 Q-109 9 -99 0Z'
  b.path(shell, b.gradient(0, -60, 0, 32, '#f5f9a7', '#d6df74', '#bcb554', '#57aca2'), '#0a4a55', 3)
  b.path(
    'M-93 -4 Q-72 -44 -10 -49 Q41 -51 64 -11 Q75 8 38 22 Q-23 47 -96 11 Q-102 8 -93 -4Z',
    '#a0bb61'
  )
  plates.forEach(([d, color]) => b.path(d, color, '#376948', 1.2))
  if (recolor) b.path(shell, '#f050b3b8')
  b.path('M-88 -10 Q-30 -72 35 -40 Q-36 -57 -88 -10Z', '#fff9bc')
  b.group(-2, -5, 0.93, () => emblem(b, pattern))
  b.group(47, 14, 1, () => fin(b), 0.32 + beat * 0.41)
}
