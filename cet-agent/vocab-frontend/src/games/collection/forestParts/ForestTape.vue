<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from 'vue'
import ForestTrace from './ForestTrace.vue'

const props = defineProps<{
  selected: number[]
  length: number
  labels: string[]
  passed: boolean
}>()
const playing = ref(-1)
const silent = ref(false)
let context: AudioContext | undefined
let timer: ReturnType<typeof setTimeout> | undefined
const clipDuration = 640

function stop() {
  clearTimeout(timer)
  playing.value = -1
  void context?.close().catch(() => {})
  context = undefined
}

// Only play synthetic bird calls on request. This does not play or change the spoken clues.
function whistle(ctx: AudioContext, id: number) {
  function note(
    offset: number,
    startPitch: number,
    endPitch: number,
    duration: number,
    volume: number
  ) {
    const start = ctx.currentTime + offset
    const voice = ctx.createOscillator()
    const envelope = ctx.createGain()
    voice.frequency.setValueAtTime(startPitch, start)
    voice.frequency.exponentialRampToValueAtTime(endPitch, start + duration)
    envelope.gain.setValueAtTime(0.0001, start)
    envelope.gain.exponentialRampToValueAtTime(volume, start + 0.024)
    envelope.gain.exponentialRampToValueAtTime(0.0001, start + duration)
    voice.connect(envelope).connect(ctx.destination)
    voice.start(start)
    voice.stop(start + duration)
  }
  if (id === 0) note(0, 780, 2430, 0.53, 0.09)
  if (id === 1) note(0, 600, 570, 0.54, 0.1)
  if (id === 2) {
    note(0.08, 1730, 910, 0.12, 0.085)
    note(0.31, 1730, 910, 0.12, 0.085)
  }
  if (id === 3) note(0, 965, 926, 0.49, 0.018)
}

function play(i: number) {
  if (i >= props.selected.length) return stop()
  playing.value = i
  try {
    if (!context) {
      const ctx = new AudioContext()
      context = ctx
      if (ctx.state === 'suspended') {
        void ctx.resume().catch(() => {
          if (ctx === context) silent.value = true
        })
      }
    }
    whistle(context, props.selected[i])
  } catch {
    silent.value = true
  }
  timer = setTimeout(() => play(i + 1), clipDuration)
}

watch([() => props.selected.join(','), () => props.passed], stop)
onBeforeUnmount(stop)
</script>

<template>
  <div class="forest-tape">
    <div class="forest-tape-tracks" aria-label="已拼接的片段">
      <div
        v-for="n in length"
        :key="n"
        class="forest-tape-slot"
        :class="{ 'forest-tape-active': playing === n - 1 }"
      >
        <ForestTrace v-if="selected[n - 1] != null" :id="selected[n - 1]" />
        <span>{{ n }} {{ labels[selected[n - 1]] || '待拼接' }}</span>
      </div>
    </div>
    <button
      type="button"
      :disabled="!selected.length"
      :aria-pressed="playing >= 0"
      @click="playing >= 0 ? stop() : play(0)"
    >
      <svg viewBox="0 0 20 20" aria-hidden="true">
        <path :d="playing >= 0 ? 'M4 4 H16 V16 H4Z' : 'M5 3 L17 10 L5 17Z'" fill="currentColor" />
      </svg>
      {{ playing >= 0 ? '停止' : silent ? '预览声纹' : '试听拼接' }}
    </button>
    <span v-if="silent" class="forest-tape-note" role="status"
      >暂时无法发声，可对照亮起的声纹。</span
    >
  </div>
</template>

<style scoped>
.forest-tape {
  background: #143f3f;
  border-radius: 11px;
  padding: 10px;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  color: #efffcf;
}
.forest-tape-tracks {
  flex: 1 1 320px;
  min-width: 0;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 6px;
}
.forest-tape-slot {
  display: flex;
  flex-direction: column;
  justify-content: end;
  height: 66px;
  position: relative;
  flex: 1;
  min-width: 0;
  border-radius: 6px;
  background: #092e31;
  border: 1px dashed #8eb6a9;
}
.forest-tape-slot span {
  font-size: clamp(11px, 2.8cqi, 13px);
  line-height: 21px;
  white-space: nowrap;
  text-align: center;
}
.forest-tape-active {
  outline: 2px solid #ffdf7d;
  color: #ffdf7d;
}
.forest-tape button {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 3px;
  border: 0;
  padding: 0 10px;
  flex: 1 1 77px;
  min-height: 39px;
  background: #ffdf8c;
  color: #1c403a;
  font: inherit;
  font-weight: 600;
  font-size: 14px;
  border-radius: 20px;
  cursor: pointer;
}
.forest-tape button:disabled {
  opacity: 0.6;
  cursor: default;
}
.forest-tape button svg {
  width: 18px;
  height: 18px;
}
.forest-tape-note {
  width: 100%;
  text-align: center;
  font-size: 12px;
}
@media (prefers-reduced-motion: no-preference) {
  .forest-tape-active::after {
    position: absolute;
    content: '';
    width: 1.5px;
    height: 65%;
    background: #f6ffa5;
    left: 0;
    top: 0;
    animation: forest-scan 0.64s linear;
  }
  @keyframes forest-scan {
    to {
      left: 98%;
    }
  }
}
</style>
