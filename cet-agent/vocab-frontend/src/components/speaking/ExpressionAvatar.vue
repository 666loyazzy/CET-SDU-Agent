<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, useId, watch } from 'vue'
import { motionAllowed } from '@/composables/studyMotion'
import type { ExpressionIntent } from '@/live2d/expressions'
import type { MotionState } from '@/live2d/interactionMotion'
import { LipSync } from '@/live2d/lipSync'
import { expressionFrames as poses } from './expressionFrames'

const props = defineProps<{ busy?: boolean }>()
const emit = defineEmits<{ ready: []; failed: [message: string] }>()
const base = import.meta.env.BASE_URL + 'models/expressions/'
const uid = 'pose-' + useId()
const index = ref(0)
const ready = ref(false)
const failed = ref(false)
const loaded = new Set<number>()
let timer: number | undefined

function loadedFrame(frame: number) {
  if (ready.value || failed.value) return
  loaded.add(frame)
  if (loaded.size === poses.length) {
    ready.value = true
    emit('ready')
  }
}
function failedFrame() {
  if (failed.value) return
  failed.value = true
  ready.value = false
  emit('failed', '图片加载失败，请重新选择晓艳老师。')
}

// The carousel and the one-shot soundtrack have independent clocks.
function syncRotation() {
  window.clearInterval(timer)
  if (document.hidden) stopDub()
  if (!ready.value || document.hidden || !motionAllowed.value) return
  timer = window.setInterval(() => { index.value = (index.value + 1) % poses.length }, 2000)
}
watch([ready, motionAllowed], syncRotation, { flush: 'sync' })
onMounted(() => {
  document.addEventListener('visibilitychange', syncRotation)
  window.addEventListener('pagehide', stopDub)
})

const clip = ref<HTMLAudioElement>()
const playing = ref(false)
const playbackError = ref(false)
const position = ref(0)
const duration = ref(18.426)
const speaking = ref(false)
const busy = computed(() => props.busy || speaking.value)
// Relative energy of the edited clip in 28 equal time windows.
const bars = [6, 14, 16, 11, 10, 8, 14, 8, 13, 12, 10, 13, 16, 18, 5, 22, 11, 14, 13, 13, 17, 15, 20, 21, 25, 19, 19, 16]
const seconds = computed(() => Math.round(playing.value ? duration.value - position.value : duration.value))
let playId = 0
function stopDub() {
  ++playId
  if (playing.value) clip.value?.pause()
  playing.value = false
  position.value = 0
}
function failedDub() {
  if (!playing.value) return
  stopDub()
  playbackError.value = true
}
async function toggleDub() {
  if (playing.value) return stopDub()
  const audio = clip.value
  if (busy.value || !audio || document.hidden) return
  const id = ++playId
  playbackError.value = false
  playing.value = true
  try {
    if (audio.error) audio.load()
    audio.currentTime = 0
    await audio.play()
  } catch {
    if (id === playId) failedDub()
  }
}
function syncTime() {
  const audio = clip.value
  if (!audio) return
  if (Number.isFinite(audio.duration) && audio.duration > 0) duration.value = audio.duration
  if (playing.value) position.value = audio.currentTime
}
watch(busy, value => { if (value) stopDub() }, { flush: 'sync' })

// Live conversation uses the same queued speech playback as the other partners.
let speech: LipSync | undefined
let revision = 0
function stopSpeech() {
  ++revision
  speech?.stop()
  speaking.value = false
  stopDub()
}
async function speak(data: ArrayBuffer) {
  const id = ++revision
  speaking.value = true
  try {
    speech ??= new LipSync(new AudioContext())
    if (speech.audio.state === 'suspended') await speech.audio.resume()
    if (id === revision) await speech.playFromArrayBuffer(data)
  } finally {
    if (id === revision) speaking.value = false
  }
}
onBeforeUnmount(() => {
  document.removeEventListener('visibilitychange', syncRotation)
  window.removeEventListener('pagehide', stopDub)
  window.clearInterval(timer)
  stopSpeech()
  void speech?.audio.close().catch(() => {})
})
defineExpose({
  isReady: () => ready.value, speak, stopSpeech, noteActivity: stopDub,
  setState(state: MotionState) { if (state !== 'idle') stopDub() },
  applyExpressionIntent(_intent: ExpressionIntent) {},
})
</script>

<template>
  <div class="expression-stage">
    <svg class="portraits" :class="{ ready }" :data-frame="index + 1" viewBox="0 0 1024 500"
      role="img" aria-label="晓艳老师的六张表情照">
      <g v-for="(pose, i) in poses" :key="i" :transform="pose.transform" :visibility="i === index ? 'visible' : 'hidden'">
        <defs>
          <clipPath :id="uid + '-' + i"><path :d="pose.outline" clip-rule="evenodd" /></clipPath>
        </defs>
        <image :href="base + (i + 1) + '.jpg'" :width="pose.width" :height="pose.height"
          :clip-path="`url(#${uid}-${i})`" @load="loadedFrame(i)" @error="failedFrame" />
      </g>
    </svg>
    <span v-if="!ready" role="status">{{ failed ? '图片加载失败，请重新选择晓艳老师。' : '正在加载晓艳老师…' }}</span>
    <audio ref="clip" :src="base + 'voice.mp3'" preload="metadata" @ended="stopDub" @error="failedDub"
      @loadedmetadata="syncTime" @timeupdate="syncTime" />
    <div class="controls">
      <button type="button" :disabled="busy" :aria-pressed="playing" @click="toggleDub">
        <span class="play-icon" aria-hidden="true"></span>
        {{ playing ? '停止配音' : '播放配音' }}
        <span class="wave" aria-hidden="true">
          <i v-for="(height, i) in bars" :key="i" :style="{ height: height + 'px' }"
            :class="{ played: i < bars.length * position / duration }" />
        </span>
        <span class="duration" aria-hidden="true">0:{{ String(seconds).padStart(2, '0') }}</span>
      </button>
      <small v-if="playbackError" role="status">配音播放失败，请重试</small>
    </div>
  </div>
</template>

<style scoped>
.expression-stage {
  position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;
  container-type: size; color: var(--cet-ink); gap: clamp(6px, 3cqh, 24px);
}
.portraits {
  width: min(98%, 1120px); max-height: calc(100% - 104px); min-height: 0; flex: none;
  pointer-events: none; user-select: none;
}
.portraits:not(.ready) { opacity: 0; }
.expression-stage > span { position: absolute; top: 40%; }
.controls { position: relative; }
.controls button {
  display: flex; align-items: center; justify-content: center; gap: 12px; border-radius: 100px;
  padding: 9px 23px 9px 10px; border: 1px solid var(--sp-line); background: var(--cet-surface);
  font: 650 18px/1.25 var(--cet-font); color: var(--cet-ink); cursor: pointer;
  box-shadow: 0 12px 24px -8px var(--sp-shadow);
}
.controls button:hover:enabled { background: var(--cet-surface-2); border-color: #df8d48; }
.controls button:disabled { opacity: .55; cursor: default; }
.play-icon {
  display: grid; place-items: center; height: 42px; width: 42px; border-radius: 50%;
  background: linear-gradient(145deg, #f77a2f, #c34914);
}
.play-icon::after { content: ''; margin-left: 4px; border-left: 14px solid white; border-block: 9px solid transparent; }
[aria-pressed=true] .play-icon::after { border: none; margin: 0; width: 15px; height: 15px; border-radius: 3px; background: white; }
.wave { margin-left: 6px; display: flex; gap: 2px; align-items: center; color: #788499; }
.wave i { width: 3px; border-radius: 10px; background: currentColor; }
.wave .played { color: var(--cet-brand); }
.duration { font-size: 15px; font-weight: 500; font-variant-numeric: tabular-nums; color: var(--cet-muted); }
.controls small { position: absolute; top: calc(100% + 8px); inset-inline: 0; text-align: center; }
@container (max-width: 550px) or (max-height: 350px) {
  .controls button { font-size: 16px; padding: 6px 14px 6px 6px; gap: 8px; }
  .play-icon { width: 34px; height: 34px; }
  .wave { gap: 1px; }
  .wave i { width: 2px; }
  .portraits { max-height: calc(100% - 68px); }
}
@container (max-width: 300px) {
  .wave { display: none; }
}
</style>
