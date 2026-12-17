<script setup lang="ts">
import { computed, ref, shallowRef, watch } from 'vue'
import { motionAllowed } from '@/composables/studyMotion'
import { pitchCeiling, pitchFloor } from '@/utils/livePitch'

const props = defineProps<{
  level: number
  active: boolean
  pitchHz?: number | null
  elapsed?: number
  paused?: boolean
}>()
const live = computed(() => motionAllowed.value && props.active && !props.paused)
const volume = computed(() => Number.isFinite(props.level) ? Math.max(0, Math.min(1, props.level)) : 0)
const pitch = computed(() => {
  const hz = props.pitchHz
  return volume.value && hz != null && hz >= pitchFloor && hz <= pitchCeiling ? hz : null
})
const windowSeconds = 4
const history = shallowRef<{ time: number; level: number; hz: number | null }[]>([])
const pitchY = (hz: number) => 4 + 80 * Math.log(pitchCeiling / hz) / Math.log(pitchCeiling / pitchFloor)
const ticks = [400, 200, 100].map(hz => ({ hz, y: pitchY(hz) }))

watch([live, () => props.elapsed], ([enabled, time]) => {
  if (!enabled || time === undefined || time <= 0) {
    history.value = []
    return
  }
  const frames = history.value.filter(frame => frame.time > time - windowSeconds && frame.time < time)
  frames.push({ time, level: volume.value, hz: pitch.value })
  history.value = frames
}, { immediate: true })

const paths = computed(() => {
  const frames = history.value
  const now = frames[frames.length - 1]?.time ?? 0
  let tone = '', energy = '', area = ''
  let previousX = '', previousTime = 0
  let voiced = false, audible = false
  for (const { time, hz, level } of frames) {
    const x = (1000 * (1 - (now - time) / windowSeconds)).toFixed(1)
    const gap = time - previousTime > 0.12
    if (hz !== null) {
      tone += (voiced && !gap ? 'L' : 'M') + x + ' ' + pitchY(hz).toFixed(2)
    }
    if (audible && (gap || level === 0)) area += 'L' + previousX + ' 124Z'
    if (level > 0) {
      const point = x + ' ' + (124 - level * 32).toFixed(2)
      const start = !audible || gap
      energy += (start ? 'M' : 'L') + point
      if (start) area += 'M' + x + ' 124'
      area += 'L' + point
    }
    voiced = hz !== null
    audible = level > 0
    previousTime = time
    previousX = x
  }
  if (audible) area += 'L' + previousX + ' 124Z'
  return { tone, energy, area }
})

const samples = ref(Array<number>(14).fill(0))
watch([live, volume], ([enabled, level]) => {
  if (props.elapsed !== undefined) return
  if (!enabled) {
    samples.value.fill(0)
    return
  }
  samples.value = [level, ...samples.value.slice(0, 13)]
}, { immediate: true })
const bars = computed(() => Array.from({ length: 27 }, (_, index) => {
  const offset = Math.abs(13 - index)
  return {
    '--bar': String(.075 + .925 * Math.sqrt(samples.value[offset])),
    '--depth': (13 - offset) * 2 + 'px',
  }
}))
</script>

<template>
  <div
    v-if="active && elapsed !== undefined"
    class="voice-ribbon voice-chart"
    role="group"
    aria-label="实时音高与音量"
    :data-pitch-hz="pitch?.toFixed(1) ?? ''"
    :data-level="volume.toFixed(3)"
    :data-voiced="pitch !== null"
  >
    <div class="voice-readings">
      <span class="voice-frequency">
        音高 <b>{{ pitch === null ? '—' : Math.round(pitch) }}</b> Hz
      </span>
      <span class="voice-volume">音量 <b>{{ Math.round(volume * 100) }}</b>%</span>
      <span v-if="live" class="voice-window">最近 {{ windowSeconds }} 秒</span>
    </div>
    <div v-if="live" class="voice-plot" aria-hidden="true">
      <span v-for="tick in ticks" :key="tick.hz" class="pitch-tick" :style="{ top: tick.y + 'px' }">
        {{ tick.hz }}
      </span>
      <span class="energy-tick">音量</span>
      <svg viewBox="0 0 1000 124" preserveAspectRatio="none" fill="none">
        <path class="voice-grid" d="M250 0V124M500 0V124M750 0V124" />
        <path v-for="tick in ticks" :key="tick.hz" class="voice-grid" :d="'M0 ' + tick.y + 'h1000'" />
        <path class="energy-area" :d="paths.area" />
        <path class="energy-line" :d="paths.energy" />
        <path class="pitch-halo" :d="paths.tone" />
        <path class="pitch-line" :d="paths.tone" />
      </svg>
      <span v-if="pitch !== null" class="pitch-marker" :style="{ top: pitchY(pitch) + 'px' }" />
      <span v-if="volume > 0" class="energy-marker" :style="{ bottom: volume * 32 + 'px' }" />
    </div>
  </div>
  <div v-else-if="live" class="voice-ribbon voice-bars" aria-hidden="true">
    <i v-for="(style, index) of bars" :key="index" :style="style"></i>
  </div>
</template>

<style scoped>
.voice-chart {
  --pitch-color: var(--cet-brand-deep, #285baa);
  --energy-color: var(--flow-active, #996919);
  box-sizing: border-box;
  width: 100%;
  min-width: 0;
  margin-top: 12px;
  padding: 10px clamp(10px, 2vw, 20px) 12px;
  border: 1px solid var(--cet-card-border, #e3e8f0);
  border-radius: 16px;
  color: var(--cet-muted, #66758a);
  background: linear-gradient(105deg, var(--cet-card-bg, #fff), var(--cet-input-bg, #f6f9ff));
  font-size: 13px;
  font-variant-numeric: tabular-nums;
  line-height: 1.4;
  pointer-events: none;
}
.voice-readings, .voice-readings > span { display: flex; align-items: center; }
.voice-readings { flex-wrap: wrap; gap: 4px clamp(12px, 3vw, 30px); }
.voice-frequency { color: var(--pitch-color); }
.voice-volume { color: var(--energy-color); }
.voice-frequency::before, .voice-volume::before {
  content: '';
  width: 12px;
  height: 3px;
  border-radius: 3px;
  margin-right: 6px;
  background: currentColor;
}
.voice-volume::before { height: 7px; border-radius: 2px; opacity: 0.75; }
.voice-readings b { min-width: 3ch; text-align: right; margin: 0 3px 0 5px; font-size: 19px; font-weight: 600; }
.voice-window { margin-left: auto; font-size: 12px; }
.voice-plot {
  position: relative;
  height: 124px;
  margin: 8px 6px 0 38px;
  box-shadow: inset 0 -1px var(--cet-line, #e2e8f0);
  border-right: 1px solid var(--cet-line, #e2e8f0);
}
.pitch-tick, .energy-tick {
  position: absolute;
  right: calc(100% + 10px);
  transform: translateY(-50%);
  font-size: 11px;
  white-space: nowrap;
}
.energy-tick { top: 108px; color: var(--energy-color); }
.voice-plot svg { display: block; width: 100%; height: 100%; }
.voice-plot path { vector-effect: non-scaling-stroke; stroke-linejoin: round; stroke-linecap: round; }
.voice-grid { stroke: var(--cet-line, #e2e8f0); stroke-dasharray: 3 4; }
.energy-area { fill: var(--energy-color); opacity: 0.19; }
.energy-line { stroke: var(--energy-color); stroke-width: 1.6; }
.pitch-halo { stroke: var(--cet-brand, #3977d5); stroke-width: 8; opacity: 0.13; }
.pitch-line { stroke: var(--pitch-color); stroke-width: 2.6; }
.pitch-marker, .energy-marker {
  position: absolute;
  right: 0;
  width: 10px;
  height: 10px;
  border: 2px solid var(--cet-card-bg, #fff);
  border-radius: 50%;
  background: var(--pitch-color);
  transform: translate(50%, -50%);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--pitch-color) 14%, transparent);
}
.energy-marker {
  width: 7px;
  height: 7px;
  background: var(--energy-color);
  border-width: 1px;
  box-shadow: none;
  transform: translate(50%, 50%);
}
.voice-bars { display: flex; align-items: center; justify-content: center; gap: 2%; width: 100%; height: 54px; color: var(--cet-brand); pointer-events: none; perspective: 310px; }
.voice-bars i {
  display: block; flex: 0 0 1.55%; height: 100%; border-radius: 6px; background: currentColor;
  transform: translateZ(var(--depth)) rotateY(-28deg) scaleY(var(--bar));
  box-shadow: 2px 1px color-mix(in srgb, currentColor 58%, white);
  transition: transform 90ms ease-out;
}
.voice-bars i:nth-child(n+12):nth-child(-n+16) { color: #d29837; }
</style>
