import { onBeforeUnmount, ref, shallowRef } from 'vue'
import type { Choice } from './content'

type Item = { id: number; variant: number; placed?: boolean; chain?: number[]; choice?: undefined } | { choice: Choice; id?: undefined; variant?: undefined }
type Target = { key: string; piece: number; at?: number }
type Press = {
  x: number
  y: number
  pointer: number
  touch: boolean
  item: Item
  source: HTMLElement
  canvas: HTMLElement
  parent: HTMLElement | null
}

function scrollParent(canvas: HTMLElement) {
  for (let el = canvas.parentElement; el; el = el.parentElement) {
    if (/auto|scroll/.test(getComputedStyle(el).overflowY)) return el
  }
  return null
}

function viewport({ canvas, parent }: Press) {
  const box = canvas.getBoundingClientRect()
  const clip = parent?.getBoundingClientRect()
  const top = Math.max(0, clip?.top ?? 0)
  const bottom = Math.min(window.innerHeight, clip?.bottom ?? window.innerHeight)
  return {
    box, top, bottom,
    left: Math.max(box.left, 0, clip?.left ?? 0),
    right: Math.min(box.right, window.innerWidth, clip?.right ?? window.innerWidth),
    start: Math.max(top, box.top),
    end: Math.min(bottom, box.bottom),
  }
}

function slotTarget(p: Press, x: number, y: number, view: ReturnType<typeof viewport>) {
  const choice = p.item.choice
  if (!choice) {
    const piece = p.item.id
    if (piece === 1) return {key:'',piece}
    const marker = p.canvas.querySelector<HTMLElement>('.landing-zone')
    if (marker) {
      const zone = marker.getBoundingClientRect()
      if (y >= zone.top && y < zone.bottom) return {key:'',piece,at:Number(marker.dataset.at)}
    }
    const rows = p.canvas.querySelectorAll<HTMLElement>('[data-block]')
    let at = 0
    for (const row of rows) {
      const id = Number(row.dataset.block)
      if (id === 1 || id === 9 || id === piece || p.item.chain?.includes(id)) continue
      const rect = row.getBoundingClientRect()
      if (y < rect.top + rect.height / 2) return {key:'',piece,at}
      at++
    }
    return {key:'',piece,at}
  }
  const direct = document.elementFromPoint(x, y)?.closest<HTMLElement>('[data-slot][data-owner]')
  const valid = (cell: HTMLElement) => {
    const key = cell.dataset.slot
    const piece = Number(cell.dataset.owner)
    if (key && choice.slots.includes(key) && Number.isInteger(piece) && piece > 0 && !cell.matches(':disabled')) {
      return { key, piece }
    }
  }
  if (direct && p.canvas.contains(direct)) return valid(direct)

  let nearest: Target | undefined
  let distance = p.touch ? 21 : 13
  for (const cell of p.canvas.querySelectorAll<HTMLElement>('[data-slot][data-owner]')) {
    if (cell.classList.contains('filled')) continue
    const target = valid(cell)
    if (!target) continue
    const rect = cell.getBoundingClientRect()
    const left = Math.max(rect.left, view.left)
    const right = Math.min(rect.right, view.right)
    const top = Math.max(rect.top, view.start)
    const bottom = Math.min(rect.bottom, view.end)
    if (left >= right || top >= bottom) continue
    const d = Math.hypot(Math.max(left - x, x - right, 0), Math.max(top - y, y - bottom, 0))
    if (d < distance) {
      distance = d
      nearest = target
    }
  }
  return nearest
}

export function useBlockDrag(drop: (item: Item, target: Target) => void) {
  const moving = shallowRef<Item>()
  const point = ref({ x: 0, y: 0 })
  const over = ref<Target>()
  let press: Press | undefined
  let x = 0, y = 0
  let frame = 0, previous = 0
  let muteUntil = 0

  function locate() {
    if (!press || !moving.value) return
    const view = viewport(press)
    const inside = x >= view.left && x < view.right && y >= view.start && y < view.end
    const target = inside ? slotTarget(press, x, y, view) : undefined
    if (target?.key !== over.value?.key || target?.piece !== over.value?.piece || target?.at !== over.value?.at) over.value = target
  }

  function scroll(now: number) {
    frame = 0
    if (!press || !moving.value) return
    const { canvas, parent } = press
    const { box, left, right, top, bottom, start, end } = viewport(press)
    if (x < left || x >= right || y < top || y >= bottom) return
    const edge = Math.min(64, Math.max(24, (end - start) * 0.2))
    const direction = y < start + edge ? -1 : y > end - edge ? 1 : 0
    if (!direction) return
    const distance = direction < 0 ? y - start : end - y
    const clipped = direction < 0 ? box.top < top - 1 : box.bottom > bottom + 1
    const scroller = clipped && parent ? parent : canvas
    if (scroller === canvas && distance < -12) return
    const elapsed = previous ? Math.min(32, now - previous) : 16
    previous = now
    const speed = 100 + 620 * (1 - Math.max(0, distance) / edge) ** 2
    const before = scroller.scrollTop
    scroller.scrollTop += direction * Math.max(1, Math.round(speed * elapsed / 1000))
    if (scroller.scrollTop !== before) {
      locate()
      frame = requestAnimationFrame(scroll)
    }
  }

  function refresh() {
    if (!moving.value) return
    locate()
    if (!frame) frame = requestAnimationFrame(scroll)
  }

  function move(e: PointerEvent) {
    if (!press || e.pointerId !== press.pointer) return
    x = e.clientX
    y = e.clientY
    if (!moving.value && Math.hypot(x - press.x, y - press.y) < (press.touch ? 8 : 5)) return
    if (e.cancelable) e.preventDefault()
    if (!moving.value && press.item.id && press.item.placed) {
      try { press.source.setPointerCapture?.(e.pointerId) } catch {}
    }
    moving.value = press.item
    refresh()
    const lift = press.touch ? 74 : press.item.choice ? 48 : 32
    const docked = over.value && press.item.id
    const margin = Math.min(92,window.innerWidth * .35)
    point.value = {
      x: Math.min(window.innerWidth - 1.2*margin - 4,Math.max(.8*margin + 4,x)),
      y: docked && y < 158 ? y + 150 : y < lift + 30 ? y + lift : y - lift,
    }
  }

  function clearMute() {
    muteUntil = 0
    window.removeEventListener('pointerdown', clearMute, true)
  }

  function cancel() {
    const p = press
    if (!p) return
    if (moving.value) {
      muteUntil = performance.now() + 600
      window.addEventListener('pointerdown', clearMute, { capture: true, once: true })
    }
    press = undefined
    moving.value = undefined
    over.value = undefined
    cancelAnimationFrame(frame)
    frame = previous = 0
    window.removeEventListener('pointermove', move)
    window.removeEventListener('pointerup', end)
    window.removeEventListener('pointercancel', interrupt)
    window.removeEventListener('blur', cancel)
    window.removeEventListener('keydown', escape)
    window.removeEventListener('scroll', refresh, true)
    window.removeEventListener('resize', refresh)
    document.removeEventListener('visibilitychange', visibility)
    p.source.removeEventListener('lostpointercapture', interrupt)
    if (p.source.hasPointerCapture?.(p.pointer)) p.source.releasePointerCapture(p.pointer)
  }

  function interrupt(e: PointerEvent) {
    if (e.pointerId === press?.pointer) cancel()
  }
  function visibility() { if (document.hidden) cancel() }
  function escape(e: KeyboardEvent) { if (e.key === 'Escape') cancel() }

  function end(e: PointerEvent) {
    if (!press || e.pointerId !== press.pointer) return
    x = e.clientX
    y = e.clientY
    locate()
    const item = moving.value
    const target = over.value
    cancel()
    if (item && target) drop(item, target)
  }

  function begin(e: PointerEvent, item: Item) {
    if (e.button !== 0 || !e.isPrimary || press) return
    const source = e.currentTarget as HTMLElement
    if (item.id && item.placed) {
      const el = e.target as HTMLElement
      if (el.closest('.remove,.slot') || (e.pointerType === 'touch' && !el.closest('.handle'))) return
    }
    const root = source.closest('.essay-studio') ?? document
    const canvas = root.querySelector<HTMLElement>('[data-canvas]')
    if (!canvas) return
    clearMute()
    press = {
      x: e.clientX, y: e.clientY, pointer: e.pointerId, touch: e.pointerType === 'touch',
      item, source, canvas, parent: scrollParent(canvas),
    }
    try {
      if (!(item.id && item.placed)) source.setPointerCapture?.(e.pointerId)
    } catch {}
    source.addEventListener('lostpointercapture', interrupt)
    window.addEventListener('pointermove', move, { passive: false })
    window.addEventListener('pointerup', end)
    window.addEventListener('pointercancel', interrupt)
    window.addEventListener('blur', cancel)
    window.addEventListener('keydown', escape)
    window.addEventListener('scroll', refresh, true)
    window.addEventListener('resize', refresh)
    document.addEventListener('visibilitychange', visibility)
  }

  function suppress(e: MouseEvent) {
    if (e.detail && performance.now() < muteUntil) {
      clearMute()
      e.stopPropagation()
      e.preventDefault()
    }
  }
  onBeforeUnmount(() => {
    cancel()
    clearMute()
  })
  return { moving, point, over, begin, suppress }
}
