interface EyePose {
  blink: number
  wink: number
  gazeX: number
  gazeY: number
  smile: number
  surprise: number
}

type Brush = CanvasRenderingContext2D

const mix = (a: number, b: number, t: number) => a + (b - a) * t
const clamp = (v: number) => Math.min(1, Math.max(0, v))

// Individual outlines of the original bangs, temple and outer lash tips.
// Mirror the local drawing frame, not the source image (including its catchlights).
const skin = [
  'M236 504Q237 475 263 477Q275 474 271 462L283 469Q327 461 345 494L354 510Q353 547 308 549Q248 552 236 504Z',
  'M242 504Q238 476 261 475Q277 469 284 465L315 469Q338 473 354 502Q346 548 309 549Q255 552 242 504Z',
]
const fringe = [
  'M215 500Q228 505 234 497L236 487L239 517Q220 510 215 500Z',
  'M219 498Q231 502 239 495L241 487L245 517Q225 509 219 498Z',
]
const outlines = new Map<string, Path2D>()
function outline(path: string) {
  let shape = outlines.get(path)
  if (!shape) {
    shape = new Path2D(path)
    outlines.set(path, shape)
  }
  return shape
}

function eyelidBase(ctx: Brush, right: boolean) {
  const side = right ? 1 : 0
  const skinTone = ctx.createRadialGradient(344, 510, 6, 300, 509, 65)
  skinTone.addColorStop(0, '#ffdfd8')
  skinTone.addColorStop(.45, '#ffdad2')
  skinTone.addColorStop(.82, '#ffcec6')
  skinTone.addColorStop(1, '#ffbcb9')
  ctx.fillStyle = skinTone
  ctx.fill(outline(skin[side]))
  ctx.save()
  ctx.clip(outline(skin[side]))
  const blush = ctx.createLinearGradient(0, 525, 0, 550)
  blush.addColorStop(0, '#ffafae00')
  blush.addColorStop(1, '#ffb8b0d9')
  ctx.fillStyle = blush
  ctx.fillRect(238, 525, 123, 26)
  ctx.restore()

  const hairTone = ctx.createLinearGradient(223, 504, 251, 501)
  hairTone.addColorStop(0, '#ffb5c6')
  hairTone.addColorStop(.65, '#ffb0bf')
  hairTone.addColorStop(1, '#f78799')
  ctx.fillStyle = hairTone
  ctx.fill(outline(fringe[side]))
  if (right) {
    ctx.fillStyle = '#ffb2bf'
    ctx.fill(outline('M317 473Q333 492 355 502Q345 483 317 473Z'))
    ctx.fillStyle = '#dc6e7e'
    ctx.fill(outline('M317 473Q331 493 355 502Q333 490 317 473Z'))
  }
  // Continue the tapered lock at the temple underneath the outer corner.
  ctx.fillStyle = '#d94b61'
  ctx.fill(outline(right
    ? 'M241 488Q241 513 252 534Q240 517 241 488Z'
    : 'M234 494Q236 514 245 531Q234 513 234 494Z'))
}

function eye(ctx: Brush, sheet: HTMLImageElement, pose: EyePose, right: boolean) {
  const { blink, wink, gazeX, gazeY, smile, surprise } = pose
  const close = clamp(Math.max(blink, right ? wink : 0))
  const dx = gazeX * (right ? -1 : 1) * 5.25
  const dy = gazeY * 2.2
  const joy = clamp(smile + (right ? wink : 0))
  const lid = clamp(close * 9)
  const travel = clamp(Math.max(Math.abs(dx), Math.abs(dy)) * .32)
  if (lid + travel + joy + surprise < .002) return
  ctx.save()
  if (right) {
    ctx.translate(798, 0)
    ctx.scale(-1, 1)
  }
  // Upper and lower eyelids meet on a shared curve. A wink arches upwards.
  const y0 = mix(509, 519 + joy * 8, close)
  const y3 = mix(506, 527 + joy * 2, close)
  const touch1 = 539 - joy * 36
  const touch2 = 545 - joy * 44
  const hi1 = mix(485 - surprise * 4, touch1, close)
  const hi2 = mix(472 - surprise * 4, touch2, close)
  const lo1 = mix(558 - joy * 3, touch1, close)
  const lo2 = mix(553 - joy * 3, touch2, close)
  const midY = (y0 + y3 + 3 * (hi1 + hi2)) / 8

  if (lid > 0) {
    eyelidBase(ctx, right)
    // Recessed fold of the eyelid, and soft shadow just below the lashes.
    const lidShadow = ctx.createRadialGradient(299, midY, 0, 299, midY, 39)
    lidShadow.addColorStop(0, '#d4637c41')
    lidShadow.addColorStop(.72, '#df727d19')
    lidShadow.addColorStop(1, '#ef929400')
    ctx.fillStyle = lidShadow
    ctx.beginPath()
    ctx.ellipse(299, midY, 42, 32, 0, 0, Math.PI * 2)
    ctx.fill()
    ctx.fillStyle = '#ae42576e'
    ctx.beginPath()
    const crease = midY - 24 + joy * 4
    ctx.moveTo(261, crease + 6)
    ctx.quadraticCurveTo(286, crease - 10, 322, crease + 1)
    ctx.quadraticCurveTo(285, crease - 6, 261, crease + 6)
    ctx.fill()
  }

  if (!close && travel > .002) {
    // Keep the painted lighting. Move the pupil rigidly; ease the displacement
    // to zero across the sclera so the lashes and fringe remain anchored.
    ctx.save()
    ctx.clip(outline('M257 511C266 493 309 469 342 504Q342 542 306 543Q265 542 257 511Z'))
    const xs = [256, 290, 324, 344]
    const ys = [484, 496, 530, 544]
    const tx = [256, 290 + dx, 324 + dx, 344]
    const ty = [484, 496 + dy, 530 + dy, 544]
    if (right) {
      ctx.translate(798, 0)
      ctx.scale(-1, 1)
    }
    for (let i = 1; i < xs.length; i++) {
      for (let j = 1; j < ys.length; j++) {
        const x = right ? 798 - xs[i] : xs[i - 1]
        const destX = right ? 798 - tx[i] : tx[i - 1]
        ctx.drawImage(sheet, x, ys[j - 1], xs[i] - xs[i - 1], ys[j] - ys[j - 1],
          destX, ty[j - 1], tx[i] - tx[i - 1], ty[j] - ty[j - 1])
      }
    }
    ctx.restore()
  } else if (close > 0 && close < .99) {
    ctx.save()
    ctx.globalAlpha = 1
    ctx.beginPath()
    ctx.moveTo(252, y0)
    ctx.bezierCurveTo(271, hi1, 321, hi2, 345, y3)
    ctx.bezierCurveTo(321, lo2, 271, lo1, 252, y0)
    ctx.closePath()
    ctx.clip()
    const sclera = ctx.createLinearGradient(0, midY, 0, midY + 54)
    sclera.addColorStop(0, '#ba849a')
    sclera.addColorStop(.45, '#f1cdd4')
    sclera.addColorStop(.94, '#fff9f5')
    ctx.fillStyle = sclera
    ctx.fillRect(250, 468, 98, 90)
    // Translate the iris under the lids, preserving the painted pupil and highlights.
    // Use a separate clip instead of scaling the eye as it closes.
    ctx.save()
    ctx.translate(dx, dy)
    ctx.beginPath()
    ctx.moveTo(279, 490)
    ctx.bezierCurveTo(270, 513, 278, 544, 306, 545)
    ctx.bezierCurveTo(335, 545, 343, 511, 335, 491)
    ctx.quadraticCurveTo(306, 477, 279, 490)
    ctx.closePath()
    ctx.clip()
    if (right) {
      ctx.translate(798, 0)
      ctx.scale(-1, 1)
    }
    const sx = right ? 456 : 273
    ctx.drawImage(sheet, sx, 482, 69, 61, sx, 482, 69, 61 + Math.max(0, -dy))
    ctx.restore()
    const shade = ctx.createLinearGradient(0, midY, 0, midY + 21)
    shade.addColorStop(0, '#59102d47')
    shade.addColorStop(1, '#69193500')
    ctx.fillStyle = shade
    ctx.fillRect(250, midY - 8, 98, 32)
    ctx.restore()
  }

  if (lid > 0) {
    const line = ctx.createLinearGradient(226, 0, 346, 0)
    line.addColorStop(0, '#a43b45')
    line.addColorStop(.25, '#6c202c')
    line.addColorStop(.62, '#341220')
    line.addColorStop(1, '#a23e49')
    const thick = mix(14, 8, close)
    ctx.fillStyle = line
    ctx.beginPath()
    const wing = mix(-7, joy * -3, close)
    ctx.moveTo(224, y0 + wing)
    ctx.quadraticCurveTo(241, y0 - 1, 250, y0 - 8)
    ctx.bezierCurveTo(271, hi1 - thick, 320, hi2 - thick, 347, y3)
    ctx.bezierCurveTo(321, hi2, 271, hi1, 252, y0 + 2)
    ctx.quadraticCurveTo(239, y0 + 4.5, 224, y0 + wing)
    ctx.fill()
    ctx.beginPath()
    ctx.moveTo(248, y0 - 2)
    ctx.quadraticCurveTo(239, y0 - 4, 234, y0 - 13)
    ctx.quadraticCurveTo(248, y0 - 6, 263, y0 - 7 + close * 9)
    ctx.fill()
    ctx.beginPath()
    const lash = mix((hi1 + y0) * .5, y0 + 5 - joy * 12, close)
    ctx.moveTo(263, lash)
    ctx.quadraticCurveTo(254, lash - 4, 249, lash - 13)
    ctx.quadraticCurveTo(260, lash - 4, 270, lash - 2)
    ctx.fill()
    ctx.fillStyle = '#ffc0c645'
    ctx.beginPath()
    ctx.ellipse(286, midY - thick * .49, 6, 1, mix(-.24, .14, close), 0, Math.PI * 2)
    ctx.fill()
    if (close < .96) {
      ctx.fillStyle = '#9e3946be'
      ctx.beginPath()
      ctx.moveTo(345, y3)
      ctx.bezierCurveTo(321, lo2 + 1, 271, lo1 + 2.4, 252, y0)
      ctx.bezierCurveTo(271, lo1, 321, lo2, 345, y3)
      ctx.fill()
    }
  }
  const overlay = lid
  if (overlay > 0 && overlay < 1) {
    ctx.save()
    ctx.globalAlpha = 1 - overlay
    if (right) {
      ctx.translate(798, 0)
      ctx.scale(-1, 1)
    }
    const sx = right ? 440 : 210
    ctx.drawImage(sheet, sx, 449, 149, 110, sx, 449, 149, 110)
    ctx.restore()
  }
  if (close < .58 && (joy || surprise)) {
    // Expressions do not replace the open eye painting.
    ctx.globalAlpha = clamp(1 - close * 1.75) * clamp(.7 * joy + .9 * surprise)
    ctx.fillStyle = '#fffcdd'
    const x = 322 + dx
    const y = 520 + dy
    const ray = 3 + 3 * surprise
    ctx.beginPath()
    ctx.moveTo(x, y - ray)
    ctx.quadraticCurveTo(x + .7, y - .6, x + ray * .7, y)
    ctx.quadraticCurveTo(x + .6, y + .5, x, y + ray)
    ctx.quadraticCurveTo(x - .7, y + .6, x - ray * .7, y)
    ctx.quadraticCurveTo(x - .6, y - .5, x, y - ray)
    ctx.fill()
  }
  ctx.restore()
}

export function drawEyes(ctx: Brush, sheet: HTMLImageElement, pose: EyePose): void {
  eye(ctx, sheet, pose, false)
  eye(ctx, sheet, pose, true)
}
