<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, useId, watch } from 'vue'
import { motionAllowed } from '@/composables/studyMotion'
import type { ExpressionIntent } from '@/live2d/expressions'
import type { MotionState } from '@/live2d/interactionMotion'

// High-resolution reconstruction of the 00:02.300 frame. Keep the eye
// coordinates and image in the same space, even on high-density screens.
const source = import.meta.env.BASE_URL + 'models/nailong/full-hd.png'
// The original laugh and animation share one timeline, including seeks and pauses.
const laughSource = import.meta.env.BASE_URL + 'models/nailong/laugh.mp4?v=2'
const emit = defineEmits<{ ready: []; failed: [message: string] }>()
const ready = ref(false)
const error = ref('')
const state = ref<MotionState>('idle')
const speaking = ref(false)
const busy = computed(() => speaking.value || state.value !== 'idle')
let audio: AudioContext | undefined
let playing: AudioBufferSourceNode | undefined
let finish: (() => void) | undefined
let version = 0

const clip = ref<HTMLVideoElement>()
const laughing = ref(false)
const visible = ref(false)
const laughError = ref(false)
let playId = 0
let firstFrame: number | undefined
let timeout = 0

function stopLaugh() {
  laughError.value = false
  if (!laughing.value) return
  ++playId
  window.clearTimeout(timeout)
  if (firstFrame !== undefined) clip.value?.cancelVideoFrameCallback?.(firstFrame)
  firstFrame = undefined
  clip.value?.pause()
  visible.value = false
  laughing.value = false
}

function failedLaugh() {
  if (!laughing.value) return
  stopLaugh()
  laughError.value = true
}

async function toggleLaugh() {
  if (laughing.value) return stopLaugh()
  const video = clip.value
  if (!video || !motionAllowed.value || document.hidden || busy.value) return
  const id = ++playId
  laughError.value = false
  laughing.value = true
  timeout = window.setTimeout(failedLaugh, 12000)
  try {
    if (video.error) video.load()
    video.currentTime = 0
    await video.play()
    if (id !== playId) return
    // Keep the HD still underneath until the compositor has a decoded frame.
    if (typeof video.requestVideoFrameCallback === 'function') {
      firstFrame = video.requestVideoFrameCallback(() => {
        if (id !== playId) return
        firstFrame = undefined
        visible.value = true
      })
    } else if (video.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA) {
      visible.value = true
    }
  } catch {
    if (id === playId) failedLaugh()
  }
}

const uid = 'nailong-' + useId()
const closure = ref(0)
let nextBlink = 0
let frame = 0
function resetBlink() {
  window.clearTimeout(nextBlink)
  cancelAnimationFrame(frame)
  closure.value = 0
}
function scheduleBlink(first: boolean) {
  resetBlink()
  if (!ready.value || document.hidden || !motionAllowed.value || laughing.value) return
  const delay = first ? 1200 + Math.random() * 650 : 2800 + Math.random() * 2400
  nextBlink = window.setTimeout(() => {
    const started = performance.now()
    function tick(now: number) {
      const elapsed = Math.max(0, now - started)
      if (elapsed >= 248) {
        scheduleBlink(false)
        return
      }
      // Fast downstroke, brief contact, then a gentler release.
      const t = Math.min(1, elapsed / 82, (248 - elapsed) / 122)
      closure.value = t * t * (3 - 2 * t)
      frame = requestAnimationFrame(tick)
    }
    frame = requestAnimationFrame(tick)
  }, delay)
}
function syncBlink() {
  if (!ready.value || document.hidden || !motionAllowed.value) stopLaugh()
  scheduleBlink(true)
}
watch([ready, motionAllowed, laughing], syncBlink, { flush: 'sync' })
onMounted(() => {
  document.addEventListener('visibilitychange', syncBlink)
  window.addEventListener('blur', stopLaugh)
  window.addEventListener('pagehide', stopLaugh)
})

// Work in 1076 × 1462 source coordinates. The far eye is almost edge-on.
// Two lids slide over each eye, meeting on a shallow arc below its centre.
const lids = computed(() => {
  const t = closure.value
  const near = (y: number) => `M428 ${y} Q472 ${y + 14 * t} 516 ${y - 5}`
  const far = (y: number) => `M362 ${y + 4} Q375 ${y + 5 * t} 387 ${y - 5}`
  return [
    { id: 'near', top: near(108 + 45 * t), bottom: near(199 - 46 * t), left: 428 },
    { id: 'far', top: far(124 + 40 * t), bottom: far(199 - 35 * t), left: 362 },
  ]
})

function loaded() {
  ready.value = true
  emit('ready')
}
function failed() {
  ready.value = false
  error.value = '奶龙图片未加载，请重新选择角色。'
  emit('failed', error.value)
}
function stopSpeech() {
  ++version
  playing?.stop()
  finish?.()
  speaking.value = false
}
async function speak(data: ArrayBuffer) {
  stopLaugh()
  stopSpeech()
  const id = version
  speaking.value = true
  try {
    await playSpeech(data, id)
  } finally {
    if (id === version) speaking.value = false
  }
}
async function playSpeech(data: ArrayBuffer, id: number) {
  const ctx = audio ??= new AudioContext()
  if (ctx.state === 'suspended') await ctx.resume()
  if (id !== version) return
  const buffer = await ctx.decodeAudioData(data)
  if (id !== version) return
  const node = playing = ctx.createBufferSource()
  node.buffer = buffer
  node.connect(ctx.destination)
  await new Promise<void>(resolve => {
    finish = node.onended = () => {
      node.onended = null
      node.disconnect()
      if (node === playing) {
        playing = undefined
        finish = undefined
      }
      resolve()
    }
    node.start()
  })
}
onBeforeUnmount(() => {
  document.removeEventListener('visibilitychange', syncBlink)
  window.removeEventListener('blur', stopLaugh)
  window.removeEventListener('pagehide', stopLaugh)
  stopLaugh()
  resetBlink()
  stopSpeech()
  void audio?.close().catch(() => {})
})

defineExpose({
  isReady: () => ready.value, speak, stopSpeech,
  setState(value: MotionState) {
    stopLaugh()
    state.value = value
  },
  applyExpressionIntent(_intent: ExpressionIntent) {},
  noteActivity: stopLaugh,
})
</script>

<template>
  <div class="still">
    <!-- Composite before keying so the still cannot show through the moving silhouette. -->
    <div class="nailong-media">
      <img v-if="!error" :src="source" width="1076" height="1462" alt="奶龙双手扶着肚子的全身站姿"
        draggable="false" @load="loaded" @error="failed" />
      <svg v-if="closure > 0" class="eyelids" aria-hidden="true" viewBox="0 0 1076 1462">
        <defs>
          <clipPath :id="uid + '-near'">
            <ellipse cx="472" cy="150" rx="41.5" ry="36.5" transform="rotate(-16 472 150)" />
          </clipPath>
          <clipPath :id="uid + '-far'">
            <path d="M386 131 C367 141 355 170 371 191 Q381 168 386 131Z" />
          </clipPath>
          <linearGradient :id="uid + '-near-color'" gradientUnits="userSpaceOnUse" x1="481" y1="113" x2="457" y2="188">
            <stop stop-color="#ffd458" />
            <stop offset=".51" stop-color="#ffc849" />
            <stop offset="1" stop-color="#efb039" />
          </linearGradient>
          <linearGradient :id="uid + '-far-color'" gradientUnits="userSpaceOnUse" x1="364" y1="160" x2="384" y2="166">
            <stop stop-color="#ffdc81" />
            <stop offset=".54" stop-color="#ffce58" />
            <stop offset="1" stop-color="#f9c74c" />
          </linearGradient>
        </defs>
        <g v-for="eye in lids" :key="eye.id" :clip-path="`url(#${uid}-${eye.id})`">
          <path :d="`${eye.top} V100 H${eye.left} Z ${eye.bottom} V202 H${eye.left} Z`"
            :fill="`url(#${uid}-${eye.id}-color)`" />
          <path :d="eye.top" fill="none" stroke="#ac6d22" stroke-width="9" :opacity=".24 * closure" />
          <path :d="eye.top" fill="none" stroke="#502c13" stroke-width="4.3" :opacity=".9 * closure" />
        </g>
      </svg>
      <video v-if="ready && motionAllowed" ref="clip" class="laugh-clip" :class="{ visible }" :src="laughSource"
          width="1076" height="1462" preload="none" playsinline disablepictureinpicture
          aria-hidden="true" @play="!laughing && clip?.pause()" @ended="stopLaugh" @error="failedLaugh" />
    </div>
    <template v-if="ready && motionAllowed">
      <button class="laugh-hit" type="button" tabindex="-1" :disabled="busy"
        :aria-label="laughing ? '停止奶龙大笑' : '逗奶龙笑'" @click="toggleLaugh" />
      <div class="laugh-action">
        <button class="laugh-toggle" type="button" :disabled="busy" :aria-pressed="laughing" @click="toggleLaugh">
          <svg viewBox="0 0 28 28" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8"
            stroke-linecap="round" stroke-linejoin="round">
            <circle cx="14" cy="14" r="11.5" fill="#ffda6c" />
            <rect v-if="laughing" x="9.5" y="9.5" width="9" height="9" rx="1.6" fill="currentColor" />
            <path v-else d="M7.8 11.5q2.2-3.8 4.3 0m3.8 0q2.2-3.8 4.3 0M8 15.4q6 1.6 12 0a6.1 6.1 0 0 1-12 0Z" />
          </svg>
          {{ laughing ? '停止动作' : '捧腹大笑' }}
        </button>
        <span v-if="laughError" class="laugh-error" role="status">动作暂时无法播放，请重试</span>
      </div>
    </template>
    <span v-if="!ready" role="status">{{ error || '正在加载奶龙…' }}</span>
  </div>
</template>

<style scoped>
.still {
  position: absolute; inset: 0; display: grid; place-items: center;
  container-type: size; isolation: isolate; overflow: hidden;
  /* Keep the media and hit area in the same source coordinates. */
  --image-width: min(106cqw, 78cqh, 577px);
}
.nailong-media {
  position: absolute; width: var(--image-width); aspect-ratio: 1076 / 1462;
  pointer-events: none; filter: var(--nailong-matte);
}
.still img, .eyelids, .laugh-clip {
  position: absolute; inset: 0; width: 100%; height: 100%;
  object-fit: contain; user-select: none; pointer-events: none;
}
.still span { z-index: 1; color: var(--rl-link); }
.laugh-clip { opacity: 0; transition: opacity 110ms ease-in-out; }
.laugh-clip.visible { opacity: 1; }
.laugh-hit {
  position: absolute; width: calc(var(--image-width) * .61); aspect-ratio: 1 / 2;
  border: none; border-radius: 45%; background: transparent; cursor: pointer;
}
.laugh-action {
  position: absolute; top: 35%; right: calc(50% + var(--image-width) * .36 + 16px);
  display: grid; justify-items: center; gap: 8px;
}
.laugh-toggle {
  display: flex; align-items: center; gap: 8px; color: #7b4009; cursor: pointer;
  padding: 9px 17px 9px 12px; border-radius: 26px; border: 1px solid #f0ca80;
  background: linear-gradient(#fffdf4, #fff1ce); box-shadow: 0 5px 14px #ac601016;
  font: 600 15px/1.4 var(--cet-font); white-space: nowrap;
  transition: box-shadow 150ms ease, background-color 150ms ease;
}
.laugh-toggle svg { width: 26px; }
.laugh-toggle[aria-pressed=true] { background: #ffe9b0; }
.laugh-toggle:disabled { opacity: .55; }
.laugh-error { max-width: 132px; font-size: 13px; text-align: center; line-height: 1.5; }
@media (hover: hover) {
  .laugh-toggle:hover:not(:disabled) { border-color: #dfa04a; box-shadow: 0 6px 16px #ac60102e; }
}
@container (max-width: 760px) {
  .laugh-action { top: 8%; right: auto; left: clamp(10px, 5cqw, 36px); }
  .laugh-toggle {
    flex-direction: column; gap: 3px; font-size: 12px; padding: 8px 9px;
    border-radius: 16px;
  }
  .laugh-error { max-width: 68px; font-size: 12px; }
}
</style>
