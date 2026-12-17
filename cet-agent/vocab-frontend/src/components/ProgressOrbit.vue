<script setup lang="ts">
import { computed, ref } from 'vue'
import LearningModel from './LearningModel.vue'
import type { OrbitMetric } from './progressOrbitMetrics'

const props = defineProps<{ metrics: OrbitMetric[]; loading?: boolean }>()
const selectedId = ref('vocabulary')
const selected = computed(() => props.metrics.find(metric => metric.id === selectedId.value) ?? props.metrics[0])
const desk = ref<InstanceType<typeof LearningModel>>()
const modelReady = ref(false)
const expanded = ref(false)
const zoom = ref(100)
const labelValue = (metric: OrbitMetric) => metric.value == null ? '—' : metric.value.toLocaleString()
const percentage = (metric: OrbitMetric) => metric.ratio == null ? '暂无比例' : `${Math.round(metric.ratio * 100)}%`
function selectMetric(id: string) {
  if (props.metrics.some(metric => metric.id === id)) selectedId.value = id
}
function reset() { expanded.value = false; zoom.value = 100; desk.value?.reset() }
function followReference(event: MouseEvent, href: string) {
  if (!href.startsWith('#')) return
  event.preventDefault()
  const target = document.getElementById(href.slice(1))
  target?.scrollIntoView({ behavior: window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' })
  target?.focus({ preventScroll: true })
}
</script>

<template>
  <section class="progress-orbit" aria-labelledby="progress-orbit-title" :aria-busy="loading">
    <header class="orbit-heading">
      <h2 id="progress-orbit-title">学习书架</h2>
      <span v-if="loading" class="orbit-mode" role="status">正在更新记录</span>
    </header>
    <div class="orbit-workspace">
      <div class="orbit-visual">
        <LearningModel ref="desk" class="orbit-stage" model="learning-desk" alt="六本学习书：词汇、词表、复习日历、作文、听力和口语" interactive
          :selected-id="selectedId" :expanded="expanded" :zoom="zoom" @select="selectMetric" @ready="modelReady = $event" />
        <div v-if="modelReady" class="orbit-controls">
          <button type="button" :aria-pressed="expanded" @click="expanded = !expanded">{{ expanded ? '收拢书架' : '展开书架' }}</button>
          <button type="button" @click="reset">复位视角</button>
          <label class="orbit-zoom">缩放 <input v-model.number="zoom" type="range" min="80" max="125" step="5" aria-label="书架缩放" :aria-valuetext="`${zoom}%`" /></label>
        </div>
      </div>
      <div v-if="selected" :key="selected.id" class="orbit-detail" aria-live="polite" aria-atomic="true">
        <p class="orbit-scope">{{ selected.scope }}</p>
        <h3>{{ selected.label }}</h3>
        <p class="orbit-value"><strong>{{ labelValue(selected) }}</strong><span>{{ selected.unit }}</span></p>
        <p class="orbit-ratio">{{ selected.value == null ? (loading ? '正在载入数据' : '数据暂不可用') : selected.kind === 'coverage' ? `覆盖比例 ${percentage(selected)}` : `最近记录 ${selected.value} 条` }}</p>
        <p v-if="selected.kind === 'coverage'" class="orbit-explanation">{{ selected.detail }}</p>
        <dl class="orbit-facts">
          <div v-for="fact in selected.facts" :key="fact.label"><dt>{{ fact.label }}</dt><dd>{{ fact.value }}</dd></div>
        </dl>
        <a :href="selected.href" @click="followReference($event, selected.href)">{{ selected.id === 'lists' ? '查看记忆热力图' : selected.id === 'activity' ? '查看复习趋势' : '继续练习' }}</a>
      </div>
    </div>
    <div class="orbit-dimensions" role="group" aria-label="选择学习维度">
      <button v-for="metric in metrics" :key="metric.id" type="button" :aria-pressed="metric.id === selectedId" @click="selectMetric(metric.id)">
        <span>{{ metric.label }}</span><strong>{{ labelValue(metric) }}<small v-if="metric.value != null"> {{ metric.unit }}</small></strong>
      </button>
    </div>
  </section>
</template>

<style scoped>
/* Hallmark · concrete study bookcase, existing metrics and navigation preserved. */
.progress-orbit {
  --orbit-blue: #6c9dd7;
  --orbit-accent: var(--cet-brand, #3977d5);
  --orbit-wire: #bac8da;
  --orbit-paper: var(--cet-card-bg, #ffffff);
  --orbit-ink: var(--cet-ink, #253248);
  --orbit-muted: var(--cet-muted, #66758a);
  --orbit-selected: #edf4ff;
  --orbit-light: #ffffff;
  --orbit-reflection: #c7e1ff;
  --orbit-shadow: rgb(64 101 151 / 12%);
  --orbit-halo: rgb(123 175 238 / 18%);
  margin-bottom: 24px;
  padding: 28px 32px;
  background: linear-gradient(145deg, var(--orbit-paper) 46%, var(--cet-body-bg));
  color: var(--orbit-ink);
  font: 16px/1.6 var(--cet-font);
  border: 1px solid var(--cet-card-border);
  border-radius: 24px;
  box-shadow: inset 0 1px 0 var(--orbit-light), 0 18px 44px -28px var(--orbit-shadow), 0 2px 4px var(--orbit-shadow);
  min-width: 0;
}
.orbit-heading { display: flex; justify-content: space-between; align-items: baseline; gap: 16px; }
.orbit-heading h2 { margin: 0; font-size: 24px; line-height: 1.25; font-weight: 500; overflow-wrap: break-word; text-wrap: balance; }
.orbit-heading p { margin: 8px 0 0; color: var(--orbit-muted); }
.orbit-mode { color: var(--orbit-muted); white-space: nowrap; }
.orbit-workspace { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); align-items: center; gap: 28px; }
.orbit-visual { min-width: 0; }
.orbit-stage { position: relative; isolation: isolate; height: 390px; width: 100%; }
.orbit-controls { display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 8px 12px; padding: 8px; background: var(--cet-surface-2); border: 1px solid var(--cet-card-border); border-radius: 14px; }
.orbit-controls button, .orbit-dimensions button { font: inherit; color: inherit; cursor: pointer; border: 0; }
.orbit-controls button { min-height: 44px; padding: 8px 12px; background: var(--orbit-paper); border-radius: 10px; box-shadow: 0 1px 3px var(--orbit-shadow); transition: transform 160ms cubic-bezier(.23, 1, .32, 1); }
.orbit-controls button[aria-pressed='true'] { background: var(--orbit-accent); color: var(--orbit-light); }
.orbit-zoom { display: flex; align-items: center; gap: 8px; }
.orbit-zoom input { width: 88px; min-height: 44px; accent-color: var(--orbit-accent); cursor: pointer; }
.orbit-detail { min-width: 0; padding: 24px 0 24px 28px; border-left: 1px solid var(--cet-card-border); }
.orbit-scope { margin: 0 0 16px; color: var(--orbit-muted); }
.orbit-detail h3 { margin: 0; font-size: 20px; font-weight: 500; }
.orbit-value { display: flex; align-items: baseline; gap: 12px; margin: 12px 0; }
.orbit-value strong { font-family: var(--cet-serif); font-size: clamp(52px, 5vw, 76px); letter-spacing: -.035em; line-height: 1.1; font-weight: 400; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.orbit-value span { color: var(--orbit-muted); }
.orbit-ratio { margin: 0; color: var(--orbit-accent); font-weight: 500; }
.orbit-explanation { margin: 16px 0; color: var(--orbit-muted); text-wrap: pretty; }
.orbit-facts { margin: 20px 0; }
.orbit-facts div { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 4px 12px; padding: 8px 0; border-bottom: 1px solid var(--cet-card-border); }
.orbit-facts dt { color: var(--orbit-muted); }
.orbit-facts dd { margin: 0; font-variant-numeric: tabular-nums; }
.orbit-detail a { display: inline-flex; min-height: 44px; align-items: center; padding: 8px 16px; border: 1px solid var(--cet-card-border); border-radius: 10px; background: var(--orbit-paper); color: var(--orbit-accent); text-decoration: none; box-shadow: 0 2px 4px var(--orbit-shadow); }
.orbit-dimensions { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 8px; margin-top: 28px; padding-top: 24px; border-top: 1px solid var(--cet-card-border); }
.orbit-dimensions button { text-align: left; padding: 12px; background: transparent; border: 1px solid transparent; border-radius: 12px; transition: transform 160ms cubic-bezier(.23, 1, .32, 1); }
.orbit-dimensions button[aria-pressed='true'] { background: var(--orbit-selected); color: var(--orbit-accent); border-color: var(--orbit-reflection); box-shadow: inset 0 1px 0 var(--orbit-light); }
.orbit-dimensions span { display: block; }
.orbit-dimensions strong { display: block; margin-top: 4px; font-size: 26px; font-weight: 500; font-variant-numeric: tabular-nums; }
.orbit-dimensions small { font-size: 16px; }
.progress-orbit button:active { transform: scale(.97); }
.progress-orbit button:disabled { color: var(--orbit-muted); background: var(--orbit-selected); cursor: not-allowed; }
.progress-orbit :is(button, a, input, [tabindex]):focus-visible { outline: 2px solid var(--orbit-accent); outline-offset: 4px; }
@media (hover: hover) and (pointer: fine) {
  .orbit-controls button:hover, .orbit-dimensions button:hover { transform: translateY(-1px); background: var(--orbit-selected); }
  .orbit-controls button[aria-pressed='true']:hover { background: var(--orbit-accent); }
  .orbit-detail a:hover { border-color: var(--orbit-accent); }
}
@media (max-width: 800px) {
  .orbit-dimensions { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .orbit-workspace { gap: 20px; }
}
@media (max-width: 600px) {
  .progress-orbit { padding: 20px 16px; }
  .orbit-heading { align-items: flex-start; flex-wrap: wrap; gap: 8px; }
  .orbit-workspace { grid-template-columns: minmax(0, 1fr); gap: 4px; }
  .orbit-stage { height: 320px; }
  .orbit-detail { padding: 24px 0 8px; border-left: 0; border-top: 1px solid var(--cet-card-border); }
  .orbit-dimensions { margin-top: 12px; }
}
@media (prefers-reduced-motion: reduce) {
  .orbit-controls button, .orbit-dimensions button { transition: none; }
  .orbit-controls button:hover, .orbit-dimensions button:hover, .progress-orbit button:active { transform: none; }
}
</style>
