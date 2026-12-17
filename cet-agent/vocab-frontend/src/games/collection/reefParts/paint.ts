export type Ink = string | CanvasGradient
export type Point = [number, number]

// Paths are all static SVG literals. Reuse geometry for every frame and thumbnail.
const shapes = new Map<string, Path2D>()

// All artwork uses the same 240-unit high coordinate system, with width set by the viewport.
export class Brush {
  constructor(readonly c: CanvasRenderingContext2D) {}
  group(x: number, y: number, scale: number, draw: () => void, angle = 0) {
    this.c.save()
    this.c.translate(x, y)
    this.c.rotate(angle)
    this.c.scale(scale, scale)
    draw()
    this.c.restore()
  }
  gradient(x: number, y: number, u: number, v: number, ...stops: string[]) {
    const g = this.c.createLinearGradient(x, y, u, v)
    stops.forEach((color, i) => g.addColorStop(i / (stops.length - 1), color))
    return g
  }
  sky(height: number, ...stops: string[]) {
    return this.gradient(0, 0, 0, height, ...stops)
  }
  glow(x: number, y: number, size: number, center: string, edge: string) {
    const g = this.c.createRadialGradient(x, y, 0, x, y, size)
    g.addColorStop(0, center)
    g.addColorStop(1, edge)
    this.oval(x, y, size, size, g)
  }
  fill(x: number, y: number, w: number, h: number, color: Ink) {
    this.c.fillStyle = color
    this.c.fillRect(x, y, w, h)
  }
  box(x: number, y: number, w: number, h: number, r: number, color: Ink, stroke?: Ink, weight = 1) {
    this.c.beginPath()
    this.c.roundRect(x, y, w, h, r)
    this.finish(color, stroke, weight)
  }
  oval(
    x: number,
    y: number,
    rx: number,
    ry: number,
    color: Ink,
    stroke?: Ink,
    weight = 1,
    angle = 0
  ) {
    this.c.beginPath()
    this.c.ellipse(x, y, rx, ry, angle, 0, Math.PI * 2)
    this.finish(color, stroke, weight)
  }
  path(d: string, color?: Ink, stroke?: Ink, weight = 1) {
    let shape = shapes.get(d)
    if (!shape) {
      shape = new Path2D(d)
      shapes.set(d, shape)
    }
    if (color) {
      this.c.fillStyle = color
      this.c.fill(shape)
    }
    if (stroke) {
      this.c.strokeStyle = stroke
      this.c.lineWidth = weight
      this.c.stroke(shape)
    }
  }
  line(points: Point[], stroke: Ink, weight = 1) {
    this.c.beginPath()
    points.forEach(([x, y], i) => (i === 0 ? this.c.moveTo(x, y) : this.c.lineTo(x, y)))
    this.finish(undefined, stroke, weight)
  }
  label(
    value: string,
    x: number,
    y: number,
    size: number,
    color: string,
    align: CanvasTextAlign = 'center'
  ) {
    this.c.fillStyle = color
    this.c.font = 'bold ' + size + 'px ui-monospace, monospace'
    this.c.textAlign = align
    this.c.textBaseline = 'middle'
    this.c.fillText(value, x, y)
  }
  private finish(color?: Ink, stroke?: Ink, weight = 1) {
    if (color) {
      this.c.fillStyle = color
      this.c.fill()
    }
    if (stroke) {
      this.c.strokeStyle = stroke
      this.c.lineWidth = weight
      this.c.stroke()
    }
  }
}

export const wave = (t: number) => Math.sin(t)
export const scatter = (i: number) => {
  const n = Math.cos(i * 37.8561) * 8743.53
  return n - Math.floor(n)
}

export function sparkle(b: Brush, x: number, y: number, size: number, color = '#fff8bd') {
  b.group(x, y, size / 10, () =>
    b.path('M0 -12 Q1 -1 9 0 Q1 1 0 12 Q-1 1 -9 0 Q-1 -1 0 -12', color)
  )
}
