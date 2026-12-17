<script setup lang="ts">
import { computed, ref, watch, onBeforeUnmount } from 'vue'
const props = defineProps<{ file: Blob; start: string; end: string; disabled?: boolean }>()
const emit = defineEmits<{
  (e: 'update:start', value: string): void
  (e: 'update:end', value: string): void
  (e: 'seek', value: number): void
}>()
const duration = ref(0),
  waveform = ref<number[][]>([]),
  notice = ref('正在加载波形…')
let suggestion = [0, 0],
  generation = 0,
  context: AudioContext | undefined
const first = computed(() => Number(props.start || 0))
const last = computed(() => Number(props.end || duration.value))
const path = computed(() =>
  waveform.value
    .map(
      ([t, low, high]) =>
        `M${25 + (650 * t) / duration.value},${60 + low * 46}L${25 + (650 * t) / duration.value},${60 + high * 46}`
    )
    .join(' ')
)
function choose(start: number, end: number) {
  emit('update:start', (Math.floor(start * 100) / 100).toFixed(2))
  emit('update:end', (Math.floor(end * 100) / 100).toFixed(2))
}
function move(event: Event, side: string) {
  const value = Number((event.target as HTMLInputElement).value)
  if (side === 'start') choose(Math.min(value, last.value - 0.2), last.value)
  else choose(first.value, Math.max(value, first.value + 0.2))
}
watch(
  () => props.file,
  async (file) => {
    const run = ++generation
    waveform.value = []
    duration.value = 0
    notice.value = '正在本机解码波形…'
    await context?.close().catch(() => {})
    const decoder = new AudioContext()
    context = decoder
    try {
      const buffer = await decoder.decodeAudioData(await file.arrayBuffer())
      if (run !== generation) return
      if (buffer.duration > 30.01) {
        notice.value = '录音超过 30 秒，请先截短后上传。'
        return
      }
      duration.value = buffer.duration
      const samples = buffer.getChannelData(0),
        size = Math.max(1, Math.ceil(samples.length / 500))
      const wave: number[][] = []
      for (let offset = 0; offset < samples.length; offset += size) {
        let low = 0,
          high = 0
        for (let j = offset; j < Math.min(offset + size, samples.length); j++) {
          low = Math.min(low, samples[j])
          high = Math.max(high, samples[j])
        }
        wave.push([offset / buffer.sampleRate, low, high])
      }
      waveform.value = wave
      const window = Math.max(1, Math.round(buffer.sampleRate * 0.02)),
        rms: number[] = []
      for (let offset = 0; offset < samples.length; offset += window) {
        let total = 0
        const length = Math.min(window, samples.length - offset)
        for (let j = offset; j < offset + length; j++) total += samples[j] ** 2
        rms.push(Math.sqrt(total / length))
      }
      const threshold = Math.max(0.004, Math.max(...rms) * 0.08)
      const active = rms.map((level, i) => (level >= threshold ? i : -1)).filter((i) => i >= 0)
      suggestion = active.length
        ? [
            Math.max(0, active[0] * 0.02 - 0.08),
            Math.min(buffer.duration, (active[active.length - 1] + 1) * 0.02 + 0.08)
          ]
        : [0, buffer.duration]
      notice.value = '录音尚未上传。调整选区时请保留完整发音和句内停顿。'
    } catch {
      if (run === generation)
        notice.value = '波形加载失败。可先回听录音，再手动填写选区。'
    } finally {
      await decoder.close().catch(() => {})
    }
  },
  { immediate: true }
)
onBeforeUnmount(() => {
  generation++
  context?.close().catch(() => {})
})
</script>
<template>
  <section class="audio-selection" aria-label="提交前波形与选区">
    <svg v-if="duration" viewBox="0 0 700 125" role="img" aria-label="提交前录音振幅波形">
      <rect
        :x="25 + (650 * first) / duration"
        y="8"
        :width="Math.max(0, (650 * (last - first)) / duration)"
        height="96"
        rx="5"
        fill="#2563eb12"
      />
      <line x1="25" x2="675" y1="60" y2="60" stroke="#94a3b8" />
      <path :d="path" stroke="#6c92c0" fill="none" />
      <text x="25" y="121">0s</text>
      <text x="675" y="121" text-anchor="end">{{ duration.toFixed(2) }}s</text>
    </svg>
    <div v-if="duration" class="ranges">
      <label
        >选区起点 {{ first.toFixed(2) }} 秒<input
          type="range"
          min="0"
          :max="Math.max(0, duration - 0.2)"
          step=".01"
          :value="first"
          :disabled="disabled"
          aria-label="波形选区起点"
          @input="move($event, 'start')" /></label
      ><label
        >选区终点 {{ last.toFixed(2) }} 秒<input
          type="range"
          min=".2"
          :max="duration"
          step=".01"
          :value="last"
          :disabled="disabled"
          aria-label="波形选区终点"
          @input="move($event, 'end')"
      /></label>
    </div>
    <div v-if="duration" class="actions">
      <button
        :disabled="disabled || suggestion[1] - suggestion[0] < 0.2"
        @click="choose(suggestion[0], suggestion[1])"
      >
        建议完整发音选区</button
      ><button :disabled="disabled" @click="choose(0, duration)">恢复整段</button
      ><button :disabled="disabled" @click="emit('seek', first)">定位选区起点</button>
    </div>
    <p>{{ notice }}</p>
  </section>
</template>
<style scoped>
.audio-selection {
  margin: 16px 0;
  border: 1px solid var(--cet-line);
  border-radius: 12px;
  padding: 12px;
}
.audio-selection svg {
  display: block;
  width: 100%;
}
text {
  font: 12px system-ui;
  fill: var(--cet-muted);
}
.ranges {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
label,
p {
  font-size: 12px;
  color: var(--cet-muted);
  line-height: 1.8;
}
input {
  display: block;
  width: 100%;
  accent-color: #2563eb;
}
.actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 12px;
}
button {
  font: inherit;
  font-size: 12px;
  border: 1px solid var(--cet-line);
  border-radius: 8px;
  background: var(--cet-surface);
  color: var(--cet-text);
  padding: 7px;
  cursor: pointer;
}
button:disabled {
  opacity: 0.5;
}
@media (max-width: 550px) {
  .ranges {
    grid-template-columns: 1fr;
  }
}
</style>
