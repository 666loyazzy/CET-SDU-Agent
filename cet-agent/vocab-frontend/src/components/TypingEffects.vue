<script setup lang="ts">
import { onUnmounted, ref, watch } from 'vue'
import type { TypingFeedbackKind } from '@/utils/typingSound'

type Burst = { id: number; kind: TypingFeedbackKind; x: number; y: number; rays: number; duration: number }

const burstProfiles = {
  correct: { duration: 340, rays: 13, reach: 52, stagger: 10 },
  wrong: { duration: 290, rays: 8, reach: 32, stagger: 8 },
  complete: { duration: 720, rays: 34, reach: 122, stagger: 21 },
} as const

const props = defineProps<{ enabled: boolean }>()
const surface = ref<HTMLElement | null>(null)
const bursts = ref<Burst[]>([])
const timers = new Map<number, ReturnType<typeof setTimeout>>()
let sequence = 0

function remove(id: number) {
  clearTimeout(timers.get(id))
  timers.delete(id)
  bursts.value = bursts.value.filter(burst => burst.id !== id)
}

function clear() {
  timers.forEach(timer => clearTimeout(timer))
  timers.clear()
  bursts.value = []
}

function burst(target: HTMLElement | null, kind: TypingFeedbackKind) {
  if (!props.enabled || !surface.value || !target) return
  const bounds = surface.value.getBoundingClientRect()
  const origin = target.getBoundingClientRect()
  const id = ++sequence
  const { duration, rays } = burstProfiles[kind]
  // Bound both DOM and timers during fast typing. Nothing runs between keystrokes.
  if (bursts.value.length >= 18) remove(bursts.value[0].id)
  bursts.value.push({
    id, kind, duration,
    x: origin.left + origin.width / 2 - bounds.left,
    y: origin.top + origin.height / 2 - bounds.top,
    rays,
  })
  timers.set(id, setTimeout(() => remove(id), duration + 80))
}

function rayStyle(index: number, burst: Burst) {
  const { reach, stagger } = burstProfiles[burst.kind]
  const angle = index / burst.rays * Math.PI * 2 + burst.id * 0.37
  const distance = reach * (0.7 + (index % 5) * 0.15)
  const color = `var(--spark-color-${index % 4 + 1})`
  return {
    '--ray-x': `${Math.cos(angle) * distance * (burst.kind === 'complete' ? 1.3 : 1)}px`,
    '--ray-y': `${Math.sin(angle) * distance * (burst.kind === 'complete' ? 0.84 : 1)}px`,
    '--ray-z': `${Math.cos(3 * angle) * distance * 1.5}px`,
    '--ray-angle': `${angle}rad`,
    '--ray-delay': `${index % 4 * stagger}ms`,
    '--spark-color': color,
  }
}

watch(() => props.enabled, enabled => { if (!enabled) clear() }, { flush: 'sync' })
onUnmounted(clear)
defineExpose({ burst, clear })
</script>

<template>
  <div ref="surface" class="typing-effects" aria-hidden="true">
    <div
      v-for="effect in bursts"
      :key="effect.id"
      class="typing-burst"
      :class="`typing-burst--${effect.kind}`"
      :style="{ transform: `translate(${effect.x}px, ${effect.y}px)`, '--burst-duration': `${effect.duration}ms` }"
    >
      <i class="burst-core" />
      <i class="burst-ring" @animationend.self="remove(effect.id)" />
      <i v-if="effect.kind === 'complete'" class="burst-ring burst-ring--echo" />
      <i v-if="effect.kind === 'complete'" class="burst-ring burst-ring--outer" />
      <i v-if="effect.kind === 'complete'" class="burst-streak" />
      <i v-if="effect.kind === 'wrong'" class="burst-cross" />
      <i v-for="ray in effect.rays" :key="ray" class="burst-spark" :style="rayStyle(ray, effect)" />
    </div>
  </div>
</template>

<style scoped>
.typing-effects {
  position: absolute;
  inset: 0;
  z-index: 5;
  overflow: clip;
  pointer-events: none;
  border-radius: inherit;
}
.typing-burst {
  position: absolute;
  top: 0;
  left: 0;
  color: #69adf1;
  --burst-glow: color-mix(in srgb, currentColor 48%, transparent);
  --ring-size: 108px;
  --spark-color-1: #54a1f3;
  --spark-color-2: #82e9fa;
  --spark-color-3: #fff;
  --spark-color-4: #9f94f5;
}
.typing-burst--complete {
  color: #eabc65;
  --ring-size: 284px;
  --spark-color-1: #edb94f;
  --spark-color-2: #91e7fa;
  --spark-color-3: #fff6d0;
  --spark-color-4: #afa2fa;
}
.typing-burst--wrong {
  color: #ec6178;
  --ring-size: 90px;
  --spark-color-1: #ef536e;
  --spark-color-2: #ff98a7;
  --spark-color-3: #ffd0d7;
  --spark-color-4: #d34969;
}
.burst-core {
  position: absolute;
  inset: -29px auto auto -29px;
  width: 58px;
  height: 58px;
  border-radius: 50%;
  background: radial-gradient(circle, var(--spark-color-3), var(--burst-glow) 28%, transparent 67%);
  animation: typing-core 220ms cubic-bezier(.15, .6, .22, 1) both;
}
.typing-burst--complete .burst-core { animation-duration: 440ms; --core-spread: 4.8; }
.typing-burst--wrong .burst-core { animation-duration: 190ms; --core-spread: 1.4; }
.burst-ring {
  position: absolute;
  width: var(--ring-size);
  height: var(--ring-size);
  margin: calc(var(--ring-size) / -2);
  border: 2px solid currentColor;
  box-shadow: 0 0 15px var(--burst-glow), inset 0 0 12px var(--burst-glow);
  border-radius: 50%;
  animation: typing-ring var(--burst-duration) cubic-bezier(.16, 1, .3, 1) var(--ring-delay, 0ms) both;
}
.burst-ring--echo {
  --ring-size: 206px;
  --ring-delay: 30ms;
  color: var(--spark-color-2);
  animation-duration: 620ms;
}
.burst-ring--outer {
  --ring-size: 364px;
  --ring-delay: 76ms;
  color: var(--spark-color-4);
  border-width: 1px;
  animation-duration: 590ms;
}
.typing-burst--wrong .burst-ring { border-style: dashed; }
.burst-streak {
  position: absolute;
  top: -1px;
  left: 0;
  width: min(62vw, 440px);
  height: 2px;
  background: linear-gradient(90deg, transparent, var(--spark-color-2), var(--spark-color-3), currentColor, transparent);
  box-shadow: 0 0 15px var(--burst-glow);
  animation: typing-streak 550ms cubic-bezier(.2, .65, .3, 1) both;
}
.burst-cross {
  position: absolute;
  top: 0;
  left: 0;
  animation: typing-cross 255ms cubic-bezier(.18, .65, .3, 1) both;
}
.burst-cross::before, .burst-cross::after {
  content: '';
  position: absolute;
  inset: -12px auto auto -1px;
  width: 2px;
  height: 24px;
  border-radius: 2px;
  background: currentColor;
  box-shadow: 0 0 9px var(--burst-glow);
  transform: rotate(45deg);
}
.burst-cross::after { transform: rotate(-45deg); }
.burst-spark {
  position: absolute;
  width: 10px;
  height: 2px;
  color: var(--spark-color);
  background: currentColor;
  box-shadow: 0 0 7px currentColor;
  border-radius: 2px;
  animation: typing-spark calc(var(--burst-duration) - 70ms) cubic-bezier(.12, .65, .25, 1) var(--ray-delay) both;
}
.typing-burst--complete .burst-spark { width: 17px; height: 3px; }
.typing-burst .burst-spark:nth-child(3n) { width: 5px; height: 5px; }
.typing-burst--wrong .burst-spark { width: 7px; box-shadow: 0 0 5px currentColor; }
@keyframes typing-core {
  0% { transform: scale(.5); opacity: .8; }
  100% { transform: scale(var(--core-spread, 2.2)); opacity: 0; }
}
@keyframes typing-ring {
  0% { transform: scale(.16); opacity: .94; }
  45% { opacity: .65; }
  100% { transform: scale(1); opacity: 0; }
}
@keyframes typing-streak {
  0% { transform: translateX(-50%) scaleX(.1); opacity: 0; }
  24% { opacity: .95; }
  100% { transform: translateX(-50%) scaleX(1.25); opacity: 0; }
}
@keyframes typing-cross {
  0% { transform: translateY(-12px) scale(.55); opacity: .9; }
  100% { transform: translateY(-29px) scale(1.15); opacity: 0; }
}
@keyframes typing-spark {
  0% { transform: translate(-50%, -50%) rotate(var(--ray-angle)) scale(.3); opacity: 0; }
  16% { opacity: 1; }
  54% { opacity: .85; }
  100% {
    transform: perspective(480px) translate3d(calc(var(--ray-x) - 50%), calc(var(--ray-y) - 50%), var(--ray-z)) rotate(var(--ray-angle)) rotateX(220deg) scale(.12);
    opacity: 0;
  }
}
.typing-burst--complete .burst-spark:nth-child(4n) { color: #e2a12e; height: 7px; }
.typing-burst--complete .burst-spark:nth-child(4n+1) { color: #499ef9; height: 6px; }
@media (prefers-reduced-motion: reduce) {
  .typing-effects { display: none; }
}
</style>
