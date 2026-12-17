import * as THREE from 'three'
import { drawEyes } from './taffyEyes'
import type { Pose } from './taffyMotion'

// Art coordinates are in the two-part 1536 × 1024 transparent atlas.
// The head pivots at the base of the skull. The shoulders have a separate pivot.
const skull = { x: 399, y: 647 }
const torso = { x: 1161, y: 170, scale: 1.32, drop: 21 }

// Keep the top of the neck behind the jaw through a nod or head tilt.
// Only the short strip above the collar stretches. The shirt keeps its shape.
function neckLift(y: number) {
  return 60 * THREE.MathUtils.clamp((200 - y) / 30, 0, 1)
}

function drawMouth(ctx: CanvasRenderingContext2D, p: Pose) {
  const open = Math.max(p.mouth, .23 * p.surprise)
  if (open < .025 && Math.abs(p.smile) < .06) return
  ctx.save()
  ctx.translate(399, 616)
  const skin = ctx.createRadialGradient(0, 2, 21, 0, 2, 40)
  skin.addColorStop(0, '#ffdad2')
  skin.addColorStop(1, 'rgba(255,218,210,0)')
  ctx.fillStyle = skin
  ctx.fillRect(-42, -26, 84, 58)
  const w = 21 + 7 * p.smile + open * (6 - 12 * p.round) - p.surprise * 6
  const high = -open * 11
  const low = open * 26
  const curve = 5 + 5.2 * p.smile - 5 * p.surprise - open * 3
  const rim = new Path2D()
  rim.moveTo(-w, -curve * .5)
  rim.bezierCurveTo(-w * .66, high + curve, w * .66, high + curve, w, -curve * .5)
  rim.bezierCurveTo(w * .67, low + curve, -w * .67, low + curve, -w, -curve * .5)
  ctx.fillStyle = '#902c47'
  ctx.fill(rim)
  ctx.save()
  ctx.clip(rim)
  ctx.fillStyle = '#fa8687'
  ctx.beginPath()
  ctx.ellipse(0, low * .88 + 5, w * .88, open * 16 + 1, 0, 0, Math.PI * 2)
  ctx.fill()
  if (open > .28 && p.round < .8) {
    ctx.fillStyle = '#fff5ed'
    ctx.beginPath()
    ctx.ellipse(0, high * .62 + curve * .7 - 2, w * .86, 2 + open * 3, 0, 0, Math.PI * 2)
    ctx.fill()
  }
  ctx.restore()
  ctx.lineWidth = 1.8
  ctx.strokeStyle = '#9b3c4d'
  ctx.stroke(rim)
  ctx.fillStyle = '#fff7e9'
  ctx.beginPath()
  ctx.ellipse(-1, low * .73 + 7 + curve * .52, 4, 1.55, 0, 0, Math.PI * 2)
  ctx.fill()
  ctx.restore()
}

function piece(w: number, h: number, columns: number, rows: number) {
  const paint = document.createElement('canvas')
  paint.width = w
  paint.height = h
  const ctx = paint.getContext('2d')!
  const texture = new THREE.CanvasTexture(paint)
  texture.colorSpace = THREE.SRGBColorSpace
  texture.generateMipmaps = false
  texture.minFilter = THREE.LinearFilter
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h, columns, rows),
    new THREE.MeshBasicMaterial({ map: texture, transparent: true, depthWrite: false }))
  return { mesh, ctx, texture, positions: mesh.geometry.getAttribute('position') as THREE.BufferAttribute }
}

export function createTaffyRig(canvas: HTMLCanvasElement, artwork: HTMLImageElement,
  skirtArt: HTMLImageElement, handArt: HTMLImageElement) {
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true })
  const scene = new THREE.Scene()
  const camera = new THREE.OrthographicCamera(-600, 600, 600, -600, 1, 5000)
  camera.position.z = 2500
  const face = piece(781, 1000, 44, 54)
  const body = piece(755, 1000, 32, 100)
  const lower = piece(1024, 1536, 28, 48)
  lower.ctx.drawImage(skirtArt, 0, 0, 1024, 1536)
  const hands = [-1, 1].map(side => {
    const hand = piece(310, 460, 1, 1)
    hand.ctx.drawImage(handArt, 0, 0, 310, 460)
    hand.mesh.geometry.translate(0, -185, 0)
    hand.mesh.position.set(side * 379, -934, -5)
    hand.mesh.scale.set(-side * .82, .74, 1)
    hand.mesh.rotation.z = -side * .09
    hand.mesh.renderOrder = 1
    body.mesh.add(hand.mesh)
    return hand
  })
  const lowerRest = lower.positions.array.slice()
  const waist = -866
  const skirtWidth = 1.34
  const skirtHeight = 1.33
  lower.mesh.position.set(0, waist, -330)
  lower.mesh.frustumCulled = false
  scene.add(lower.mesh)
  const pivot = new THREE.Group()
  pivot.add(body.mesh, face.mesh)
  scene.add(pivot)
  face.mesh.renderOrder = 3
  body.mesh.renderOrder = 2
  body.ctx.drawImage(artwork, 781, 0, 755, 1000, 0, 0, 755, 1000)
  face.ctx.drawImage(artwork, 0, 0, 781, 1000, 0, 0, 781, 1000)

  // Sculpt the face, earcups and chest into shallow convex surfaces. A turn
  // around the neck displaces the nose more than the ears or the back hair.
  for (const [part, isHead] of [[face, true], [body, false]] as const) {
    const pos = part.positions
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i) + (isHead ? 781 / 2 - skull.x : 781 + 755 / 2 - torso.x)
      const y = 500 - pos.getY(i)
      if (isHead) {
        const depth = Math.max(0, 1 - (x / 309) ** 2 - ((y - 420) / 370) ** 2)
        const nose = Math.exp(-((x / 70) ** 2 + ((y - 551) / 100) ** 2))
        pos.setXYZ(i, x, skull.y - y, 154 * depth + 19 * nose)
      } else {
        const height = (torso.y - y) * torso.scale + neckLift(y)
        pos.setXYZ(i, x * torso.scale, height, 90 * Math.max(0, 1 - (x / 355) ** 2))
      }
    }
    pos.needsUpdate = true
    part.mesh.geometry.computeBoundingSphere()
  }
  const rest = face.positions.array.slice()
  const rad = Math.PI / 180
  const resize = () => {
    const { clientWidth: w, clientHeight: h } = canvas
    if (!w || !h) return
    renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1))
    renderer.setSize(w, h, false)
    // The knees sit at row 780 in skirt.png. Keep that line at the bottom
    // of the viewport while the head and jacket move independently.
    camera.top = skull.y + 30
    camera.bottom = waist - 780 * skirtHeight
    camera.right = (camera.top - camera.bottom) * w / (2 * h)
    camera.left = -camera.right
    camera.updateProjectionMatrix()
  }
  resize()
  const observer = new ResizeObserver(resize)
  observer.observe(canvas)
  return {
    draw(p: Pose) {
      const ctx = face.ctx
      ctx.clearRect(195, 412, 410, 246)
      ctx.drawImage(artwork, 195, 412, 410, 246, 195, 412, 410, 246)
      drawEyes(ctx, artwork, p)
      drawMouth(ctx, p)
      face.texture.needsUpdate = true

      const bob = p.breath * 7
      pivot.position.set(p.sway * 2.1, bob, 0)
      pivot.scale.setScalar(1 + p.lean * .023)
      body.mesh.position.set(0, -torso.drop, -190)
      body.mesh.rotation.set(0, -p.yaw * rad * .48, p.sway * rad * .18)
      body.mesh.scale.y = 1 + p.breath * .013
      // Feet stay planted. The waistband follows the jacket and the pleats
      // trail the hips a little, fading to zero above the knees.
      for (let i = 0; i < lower.positions.count; i++) {
        const x = lowerRest[i * 3]
        const y = 768 - lowerRest[i * 3 + 1]
        const w = 1 - THREE.MathUtils.smoothstep(y, 100, 825)
        const hem = Math.exp(-(((y - 480) / 245) ** 2))
        const dx = p.sway * 4 * w + hem * (p.hair * .55 + p.breath * x * .018)
        lower.positions.setXYZ(i, x * skirtWidth + dx,
          -y * skirtHeight + w * (bob - p.lean * 19) + hem * x * p.sway * .002, 0)
      }
      lower.positions.needsUpdate = true
      face.mesh.position.set(-p.yaw * .45, -p.pitch * 1.8 + p.wink * 3, 0)
      face.mesh.rotation.set(-p.pitch * rad, p.yaw * rad, -p.roll * rad, 'YXZ')
      for (let i = 0; i < face.positions.count; i++) {
        const y = rest[i * 3 + 1]!
        if (y > 50 && y < 429) continue
        const x = rest[i * 3]!
        const weight = y > 429 ? ((y - 429) / 220) ** 2 : ((50 - y) / 380) ** 2
        // The spring is attached to the ends of the hair, beyond the face.
        const drift = y > 429 ? -p.hair * .66 : p.hair * 1.7 + p.breath * Math.sign(x) * 10
        face.positions.setX(i, x + weight * drift)
      }
      face.positions.needsUpdate = true
      renderer.render(scene, camera)
    },
    dispose() {
      observer.disconnect()
      for (const { mesh, texture } of [face, body, lower, ...hands]) {
        mesh.geometry.dispose()
        mesh.material.dispose()
        texture.dispose()
      }
      renderer.dispose()
    },
  }
}
