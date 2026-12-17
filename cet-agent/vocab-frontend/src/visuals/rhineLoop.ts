// Pioneer-inspired watermark. The straight runs touch both circles tangentially,
// so the flat and folded silhouettes can use exactly the same arc-length samples.
const PI2 = 2 * Math.PI
export const cycleMs = 12_500
const radius = 130
const centre = 195
const halfWidth = 29
const tangentLength = Math.sqrt(centre ** 2 - radius ** 2)
const arc = Math.acos(-radius / centre)
const lobe = 2 * (tangentLength + radius * arc)
const length = 2 * lobe
const sections = 232
const vertices = sections * 4

function sample(distance: number) {
  const sign = distance < lobe ? 1 : -1
  const s = distance % lobe
  if (s < tangentLength || s > lobe - tangentLength) {
    const dir = s < tangentLength ? 1 : -1
    const u = dir === 1 ? s : lobe - s
    return {
      x: sign * u * tangentLength / centre, y: -dir * u * radius / centre,
      nx: radius / centre, ny: sign * dir * tangentLength / centre,
    }
  }
  const a = (s - tangentLength) / radius - arc
  return {
    x: sign * (centre + radius * Math.cos(a)), y: radius * Math.sin(a),
    nx: -Math.cos(a), ny: -sign * Math.sin(a),
  }
}

const track = Array.from({ length: sections }, (_, i) => {
  const angle = PI2 * i / sections
  return {
    ...sample(i * length / sections),
    roll: .36 * Math.sin(angle + .65) + .09 * Math.sin(3 * angle),
    lift: Math.cos(angle),
    ridge: i % 2 === 0 ? 1 : -1,
  }
})

function ease(start: number, end: number, t: number) {
  const x = Math.min(1, Math.max(0, (t - start) / (end - start)))
  return x * x * (3 - 2 * x)
}

export function loopPose(elapsed: number) {
  const t = elapsed % cycleMs / cycleMs
  const reopen = ease(.875, 1, t)
  const flat = ease(.325, .445, t) - reopen
  // One complete revolution before compression. Unfold along the same axes.
  const roll = PI2 * Math.min(1, t / .34)
  const plus = ease(.345, .445, t) - reopen
  const minus = ease(.36, .445, t) - reopen
  const caption = ease(.38, .48, t) - ease(.875, .965, t)
  const gap = 56 * (ease(.445, .47, t) - ease(.85, .875, t))
  return { flat, roll, plus, minus, caption, gap, offset: length * (t - .445) / .43 }
}

type Pose = ReturnType<typeof loopPose>
type Point = { x: number; y: number; z: number }
type Face = { a: Point; b: Point; c: Point; d: Point; depth: number; light: number }

// Palette lookup avoids constructing hundreds of CSS colours on every frame.
function palette(from: number[], to: number[]) {
  return Array.from({ length: 256 }, (_, i) =>
    'rgb(' + from.map((v, j) => Math.round(v + (to[j] - v) * i / 255)).join(',') + ')')
}
const paper = palette([39, 37, 28], [238, 234, 219])
const graphite = palette([227, 225, 217], [38, 46, 44])

export function createLoopPainter(ctx: CanvasRenderingContext2D) {
  const outline = new Path2D()
  outline.moveTo(0, 0)
  for (const station of track) outline.lineTo(station.x, station.y)
  outline.closePath()

  // Four corners per section. Reuse the mesh, the face list and the flat path.
  const points: Point[] = Array.from({ length: vertices }, () => ({ x: 0, y: 0, z: 0 }))
  const mesh: Face[] = points.map((a, i) => {
    const side = i % 4 === 3 ? i - 3 : i + 1
    return { a, b: points[(i + 4) % vertices], c: points[(side + 4) % vertices],
      d: points[side], depth: 0, light: 0 }
  })
  const visible: Face[] = []

  function fold(pose: Pose, colors: string[]) {
    const relief = 1 - pose.flat
    for (let i = 0; i < sections; i++) {
      const station = track[i]
      const angle = pose.roll + station.roll * relief
      const sin = Math.sin(angle), cos = Math.cos(angle)
      const span = halfWidth + 2.45 * station.ridge * relief
      const thickness = (10 + 5.6 * station.ridge) * relief
      for (let j = 0; j < 4; j++) {
        const width = j === 0 || j === 3 ? -span : span
        const height = j < 2 ? thickness : -thickness
        const shift = width * cos - height * sin
        const z = width * sin + height * cos + 9 * station.lift * relief
        const p = points[i * 4 + j]
        p.x = station.x + station.nx * shift + .13 * z
        p.y = station.y + station.ny * shift - .37 * z
        p.z = z
      }
    }

    visible.length = 0
    const shade = 1 - ease(.2, 1, pose.flat)
    for (let i = 0; i < vertices; i++) {
      const face = mesh[i]
      const { a, b, c, d } = face
      // Diagonal cross product gives the mean normal of a non-planar quad.
      const u = c.x - a.x, v = c.y - a.y, w = c.z - a.z
      const x = d.x - b.x, y = d.y - b.y, z = d.z - b.z
      const facing = u * y - v * x
      if (facing < .001) continue
      const nx = v * z - w * y, ny = w * x - u * z
      // Undo the oblique projection for lighting in object space.
      const nz = facing + .13 * nx - .37 * ny
      const diffuse = (-.57 * nx - .68 * ny + .46 * nz) / Math.hypot(nx, ny, nz)
      const intensity = .22 + .66 * Math.max(0, diffuse) + .1 * Math.max(0, diffuse) ** 8
      const station = track[i >> 2]
      const under = station.lift < 0 ? 1 - ease(26, 76, Math.abs(station.x)) : 0
      const brightness = intensity * (1 - .48 * under)
      face.light = shade * (colors === paper ? brightness : 1 - brightness)
      // At the crossing, keep the entire near branch in front through its roll.
      face.depth = a.z + b.z + c.z + d.z + (station.lift > 0 ? 320 : 0)
      visible.push(face)
    }
    visible.sort((a, b) => a.depth - b.depth)
    ctx.lineWidth = .85
    ctx.lineJoin = 'round'
    for (const { a, b, c, d, light } of visible) {
      ctx.fillStyle = ctx.strokeStyle = colors[Math.round(255 * light)]
      ctx.beginPath()
      ctx.moveTo(a.x, a.y)
      ctx.lineTo(b.x, b.y)
      ctx.lineTo(c.x, c.y)
      ctx.lineTo(d.x, d.y)
      ctx.closePath()
      ctx.fill()
      ctx.stroke()
    }
  }

  function mark(pose: Pose, ink: string) {
    ctx.fillStyle = ink
    if (pose.flat === 1) {
      ctx.save()
      ctx.strokeStyle = ink
      ctx.lineWidth = 2 * halfWidth
      ctx.lineJoin = 'round'
      ctx.setLineDash([length - pose.gap, pose.gap])
      ctx.lineDashOffset = -pose.offset
      ctx.stroke(outline)
      ctx.restore()
    }
    if (pose.plus > 0) {
      ctx.save()
      ctx.translate(-centre, 0)
      ctx.rotate((pose.plus - 1) * Math.PI / 2)
      ctx.scale(pose.plus, pose.plus)
      ctx.fillRect(-53, -17, 106, 34)
      ctx.fillRect(-17, -53, 34, 106)
      ctx.restore()
    }
    const m = 49 * pose.minus
    if (m > 0) ctx.fillRect(centre - m, -17, 2 * m, 34)
    if (pose.caption > 0) {
      ctx.globalAlpha = pose.caption
      ctx.font = 'bold 36px "Helvetica Neue", Arial, sans-serif'
      ctx.textAlign = 'center'
      const label = 'RHINE·LAB'
      for (let i = 0; i < label.length; i++) ctx.fillText(label[i], (i - 4) * 51, 247)
    }
  }

  return (elapsed: number, dark: boolean) => {
    const { width, height } = ctx.canvas
    if (!width || !height) return
    const pose = loopPose(elapsed)
    const colors = dark ? graphite : paper
    ctx.save()
    ctx.clearRect(0, 0, width, height)
    const scale = Math.min(width / 760, height / 454)
    ctx.translate(width / 2, height / 2 - 34 * scale)
    ctx.scale(scale, scale)
    if (pose.flat < 1) fold(pose, colors)
    mark(pose, colors[0])
    ctx.restore()
  }
}
