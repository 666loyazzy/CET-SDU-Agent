<script setup lang="ts">
import { computed } from 'vue'
import type { Measurement, Practice } from '@/api/pronunciation'
const props = defineProps<{ result: Measurement; practiceId: string; history: Practice[] }>()
const score = computed(() => props.result.score)
const rows = computed(() =>
  props.history
    .filter(
      (p) =>
        p.status === 'completed' &&
        !p.is_reference &&
        p.observations?.score_key === score.value?.comparison_key
    )
    .sort((a, b) => a.created_at - b.created_at)
)
const scored = computed(() => rows.value.filter((p) => p.observations?.score_total != null))
const index = computed(() => rows.value.findIndex((p) => p.id === props.practiceId))
const previous = computed(() =>
  index.value > 0 ? rows.value[index.value - 1].observations?.score_total : null
)
const first = computed(() => scored.value[0]?.observations?.score_total)
const best = computed(() =>
  scored.value.length ? Math.max(...scored.value.map((p) => p.observations!.score_total!)) : null
)
const delta = (a: number | null | undefined, b: number | null | undefined) =>
  a == null || b == null ? '—' : `${a - b >= 0 ? '+' : ''}${(a - b).toFixed(1)}`
const position = (i: number) =>
  rows.value.length === 1 ? 300 : 50 + (i * 500) / (rows.value.length - 1)
const line = computed(() => {
  let open = false
  return rows.value
    .map((p, i) => {
      const value = p.observations?.score_total
      if (value == null) {
        open = false
        return ''
      }
      const prefix = open ? 'L' : 'M'
      open = true
      return `${prefix}${position(i)},${170 - value * 1.35}`
    })
    .join(' ')
})
const point = (i: number, value: number) => [
  200 + (Math.sin((i * Math.PI * 2) / (score.value?.components.length || 4)) * 78 * value) / 100,
  117 - (Math.cos((i * Math.PI * 2) / (score.value?.components.length || 4)) * 78 * value) / 100
]
const polygon = (value: number) =>
  (score.value?.components || []).map((_, i) => point(i, value).join(',')).join(' ')
const radar = computed(() =>
  score.value?.components.map((p, i) => point(i, p.value || 0).join(',')).join(' ')
)
const ready = computed(
  () => !!score.value?.components.length && score.value.components.every((p) => p.value !== null)
)
</script>
<template>
  <section v-if="score" class="grade-panel" aria-label="发音训练成绩">
    <div class="grade-heading">
      <div>
        <h3>{{ score.label }}</h3>
      </div>
    </div>
    <div class="grade-hero">
      <div class="total">
        <strong>{{ score.total === null ? '—' : score.total.toFixed(1) }}</strong
        ><span>/ 100</span>
        <p v-if="score.total === null">暂无评分</p>
      </div>
      <div class="changes">
        <div>
          <small>较上次</small><b>{{ delta(score.total, previous) }}<em>分</em></b>
        </div>
        <div>
          <small>较首次</small><b>{{ delta(score.total, first) }}<em>分</em></b>
        </div>
        <div>
          <small>历史最佳</small><b>{{ best === null ? '—' : best.toFixed(1) }}<em>分</em></b>
        </div>
      </div>
    </div>
    <p v-if="score.reason" class="reason" role="status">{{ score.reason }}</p>
    <p class="scope">参照：{{ score.reference_label }}</p>
    <div class="component-grid">
      <article v-for="part in score.components" :key="part.code">
        <span>{{ part.label }}</span
        ><strong
          >{{ part.value === null ? '—' : part.value.toFixed(1) }}<small> / 100</small></strong
        >
        <div class="meter">
          <i v-if="part.value !== null" :style="{ width: part.value + '%' }" />
        </div>
        <p>本题权重 {{ Math.round(part.weight * 100) }}%</p>
      </article>
    </div>
    <details>
      <summary>查看分项评分依据</summary>
      <p v-for="part in score.components" :key="part.code">
        <b>{{ part.label }}：</b>{{ part.detail }}
      </p>
      <svg
        v-if="score.components.length"
        viewBox="0 0 400 235"
        role="img"
        aria-label="成绩分项雷达图"
      >
        <polygon
          v-for="level in [25, 50, 75, 100]"
          :key="level"
          :points="polygon(level)"
          class="radar-grid"
        />
        <polygon v-if="ready" :points="radar" class="radar-value" />
        <text
          v-for="(part, i) in score.components"
          :key="part.code"
          :x="point(i, 150)[0]"
          :y="point(i, 132)[1] + 4"
          text-anchor="middle"
        >
          {{ part.label }}
        </text>
      </svg>
    </details>
    <details class="grade-history" open>
      <summary>成绩轨迹 · {{ scored.length }} 次同条件有效评分</summary>
      <svg viewBox="0 0 600 205" role="img" aria-label="同条件训练成绩轨迹">
        <g v-for="value in [0, 25, 50, 75, 100]" :key="value">
          <line x1="50" x2="550" :y1="170 - value * 1.35" :y2="170 - value * 1.35" class="grid" />
          <text x="38" :y="174 - value * 1.35" text-anchor="end">{{ value }}</text>
        </g>
        <path :d="line" class="grade-line" />
        <template v-for="(row, i) in rows" :key="row.id">
          <circle
            v-if="row.observations?.score_total != null"
            :cx="position(i)"
            :cy="170 - row.observations.score_total * 1.35"
            r="4"
            :class="{ current: row.id === practiceId }"
          >
            <title>第 {{ i + 1 }} 遍：{{ row.observations.score_total }} 分</title>
          </circle>
        </template>
        <text x="50" y="195">第 1 遍</text>
        <text x="550" y="195" text-anchor="end">第 {{ rows.length }} 遍</text>
      </svg>
      <div class="table-scroll">
        <table>
          <thead>
            <tr>
              <th>练习时间</th>
              <th>成绩</th>
              <th>较上次</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, i) in rows" :key="row.id" :class="{ selected: row.id === practiceId }">
              <td>{{ new Date(row.created_at * 1000).toLocaleString() }}</td>
              <td>
                {{
                  row.observations?.score_total == null
                    ? '未评分'
                    : row.observations.score_total.toFixed(1) + ' 分'
                }}
              </td>
              <td>
                {{
                  i
                    ? delta(row.observations?.score_total, rows[i - 1].observations?.score_total)
                    : '建立基线'
                }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </details>
  </section>
</template>
<style scoped>
.grade-panel {
  padding: 24px;
  border: 1px solid var(--cet-line);
  border-radius: 18px;
  background: var(--cet-surface);
  min-width: 0;
}
.grade-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
h3 {
  font-size: 19px;
  margin: 7px 0;
}
small,
.version,
.scope {
  font-size: 11px;
  color: var(--cet-muted);
  line-height: 1.9;
}
.version {
  word-break: break-all;
}
.grade-hero {
  display: flex;
  justify-content: space-between;
  gap: 24px;
  align-items: center;
  margin: 20px 0;
  padding: 24px;
  border-radius: 14px;
  background: var(--cet-brand-tint);
}
.total > strong {
  font-size: 48px;
  font-weight: 650;
  color: var(--cet-brand);
}
.total > span {
  font-size: 14px;
  margin-left: 9px;
}
.total p,
.meter + p {
  font-size: 11px;
  color: var(--cet-muted);
}
.changes {
  display: flex;
  gap: 24px;
}
.changes b {
  display: block;
  font-size: 21px;
  margin-top: 8px;
}
.changes em {
  font-style: normal;
  font-size: 10px;
  font-weight: 400;
  margin-left: 5px;
}
.reason {
  font-size: 13px;
  line-height: 1.9;
  color: #a56c15;
}
.component-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
  gap: 12px;
  margin: 20px 0;
}
.component-grid article {
  padding: 14px;
  background: var(--cet-surface-2);
  border-radius: 12px;
}
.component-grid span {
  font-size: 12px;
  color: var(--cet-muted);
}
.component-grid strong {
  display: block;
  margin: 14px 0;
  font-size: 21px;
}
.meter {
  height: 5px;
  background: var(--cet-line);
  border-radius: 4px;
}
.meter i {
  display: block;
  height: 100%;
  border-radius: 4px;
  background: #359d80;
}
details {
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid var(--cet-line);
  font-size: 12px;
  line-height: 1.9;
}
summary {
  cursor: pointer;
  font-weight: 600;
}
svg {
  display: block;
  width: 100%;
  max-height: 280px;
  margin: 16px auto;
}
.grid {
  stroke: var(--cet-line);
  stroke-dasharray: 4 4;
}
text {
  font: 11px system-ui;
  fill: var(--cet-muted);
}
.grade-line {
  fill: none;
  stroke: #2563eb;
  stroke-width: 2.2;
}
circle {
  fill: #89a7ce;
}
.current {
  fill: #2563eb;
  stroke: white;
  stroke-width: 2;
}
.radar-grid {
  fill: none;
  stroke: var(--cet-line);
}
.radar-value {
  fill: #2563eb22;
  stroke: #2563eb;
  stroke-width: 2;
}
.table-scroll {
  overflow-x: auto;
}
table {
  width: 100%;
  border-collapse: collapse;
}
th,
td {
  padding: 9px 6px;
  text-align: left;
  border-bottom: 1px solid var(--cet-line);
  white-space: nowrap;
}
.selected {
  background: var(--cet-brand-tint);
}
@media (max-width: 650px) {
  .grade-panel {
    padding: 16px;
  }
  .grade-heading {
    align-items: start;
    flex-direction: column;
  }
  .grade-hero {
    align-items: start;
    flex-direction: column;
    padding: 16px;
  }
  .changes {
    gap: 25px;
  }
  .component-grid {
    grid-template-columns: 1fr 1fr;
  }
}
</style>
