<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { motionAllowed } from '@/composables/studyMotion'
import { replayRenderer, replayTrack } from '../utils/voiceReplay.js'

const props = defineProps({
  media: { type: Object, required: true },
  paused: Boolean
})
const canvas = ref()
const progress = ref()
const ready = ref(false)
const failed = ref(false)
const playing = ref(false)
const clock = ref()
const events = [
  'play',
  'playing',
  'pause',
  'seeking',
  'seeked',
  'timeupdate',
  'ended',
  'ratechange',
  'loadedmetadata'
]
let media,
  request,
  track,
  draw,
  motion,
  observer,
  frame = 0

function render() {
  cancelAnimationFrame(frame)
  if (!media || document.hidden) return
  const time = media.currentTime
  const duration = track?.duration || media.duration
  const still = props.paused || !motionAllowed.value || motion?.matches
  playing.value = !media.paused && !media.ended
  if (track) draw(track, time, still, media.ended)
  if (duration > 0 && Number.isFinite(duration)) {
    const label = time.toFixed(1) + ' / ' + duration.toFixed(1) + ' s'
    if (clock.value.textContent !== label) clock.value.textContent = label
    progress.value.max = duration
    progress.value.value = Math.min(time, duration)
    progress.value.setAttribute(
      'aria-valuetext',
      time.toFixed(2) + ' 秒，共 ' + duration.toFixed(2) + ' 秒'
    )
  }
  if (track && !still && playing.value) frame = requestAnimationFrame(render)
}

function toggle() {
  if (!media) return
  if (media.paused) media.play().catch(render)
  else media.pause()
}

function seek(event) {
  if (!media || !ready.value) return
  media.currentTime = event.target.valueAsNumber
  render()
}

function detach() {
  cancelAnimationFrame(frame)
  request?.abort()
  for (const event of events) media?.removeEventListener?.(event, render)
  track = media = null
}

async function bind() {
  detach()
  ready.value = failed.value = false
  media = props.media
  if (!media) return
  for (const event of events) media.addEventListener?.(event, render)
  request = new AbortController()
  const { signal } = request
  clock.value.textContent = ''
  render()
  try {
    const source = media.src || media.currentSrc
    if (!source) throw new Error()
    const response = await fetch(source, { signal })
    if (!response.ok) throw new Error()
    const bytes = await response.arrayBuffer()
    if (signal.aborted) return
    const Decoder = window.OfflineAudioContext || window.webkitOfflineAudioContext
    const context = new Decoder(1, 1, 24000)
    const audio = await context.decodeAudioData(bytes)
    if (signal.aborted) return
    if (!audio.length || audio.duration > 90) throw new Error()
    track = replayTrack(audio)
    ready.value = true
    render()
  } catch {
    if (!signal.aborted) failed.value = true
  }
}

onMounted(() => {
  draw = replayRenderer(canvas.value)
  motion = window.matchMedia?.('(prefers-reduced-motion: reduce)')
  motion?.addEventListener?.('change', render)
  document.addEventListener('visibilitychange', render)
  if (typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(render)
    observer.observe(canvas.value)
  }
  bind()
})
watch(() => props.media, bind)
watch(() => [props.paused, motionAllowed.value], render)
onBeforeUnmount(() => {
  detach()
  observer?.disconnect()
  motion?.removeEventListener?.('change', render)
  document.removeEventListener('visibilitychange', render)
})
</script>

<template>
  <div class="voice-replay">
    <canvas ref="canvas" :class="{ ready }" aria-label="回放波形和频谱" role="img" />
    <span v-if="!ready">{{ failed ? '波形暂不可用' : '正在读取波形…' }}</span>
    <div class="replay-rail">
      <button
        v-if="!props.media.controls"
        type="button"
        :aria-label="playing ? '暂停播放' : '继续播放'"
        @click="toggle"
      >
        <svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true">
          <path v-if="playing" d="M3 2h3v12H3zm7 0h3v12h-3z" />
          <path v-else d="M3 1.5 14 8 3 14.5Z" />
        </svg>
      </button>
      <input
        ref="progress"
        type="range"
        min="0"
        max="1"
        step="0.01"
        value="0"
        :disabled="!ready"
        aria-label="回放进度"
        @input="seek"
      />
      <small ref="clock" aria-hidden="true" />
    </div>
  </div>
</template>

<style scoped>
.voice-replay {
  position: relative;
  width: 100%;
  height: clamp(154px, 22vw, 232px);
  border-radius: 20px;
  overflow: hidden;
  background: #0a1936;
  isolation: isolate;
}
canvas {
  display: block;
  width: 100%;
  height: calc(100% - 36px);
  opacity: 0;
}
canvas.ready {
  opacity: 1;
}
span {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  font-size: 13px;
  color: #bdd6f9;
}
.replay-rail {
  position: absolute;
  inset: auto 14px 4px;
  display: flex;
  align-items: center;
  gap: 12px;
  pointer-events: auto;
  color: #a8c5e8;
  height: 32px;
}
.voice-replay .replay-rail > button {
  display: grid;
  place-items: center;
  padding: 0;
  height: 28px;
  min-height: 28px;
  width: 28px;
  border-radius: 50%;
  border: none;
  background: #234777;
  cursor: pointer;
  fill: #e0f7ff;
}
.replay-rail > small {
  font:
    500 11px/1.3 system-ui,
    sans-serif;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.replay-rail > input[type='range'] {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
  height: 24px;
  min-width: 0;
  flex: 1;
  cursor: pointer;
  accent-color: #67d8ff;
  color-scheme: dark;
}
</style>
