<script setup lang="ts">
import { computed, ref, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'

export type Step = {
  id: string
  status: string
  started_at: number
  finished_at?: number
  skill_version?: string
  message?: string
  validation?: string
  harness_version?: string
}
const props = defineProps<{ trace: Step[]; busy?: boolean; teaching?: boolean }>()
const stages = computed(() =>
  props.teaching
    ? [
        ['coach.context', '回顾录音与练习'],
        ['coach.skills', '准备教学内容'],
        ['coach.generate', '生成针对性建议'],
        ['coach.validate', '核对建议'],
        ['coach.save', '保存教学记录']
      ]
    : [
        ['audio.decode', '读取录音'],
        ['audio.quality', '录音质量检查'],
        ['praat.extract', '提取音高'],
        ['text.align', '英文词语定位'],
        ['prosody.features', '分析韵律'],
        ['prosody.assess', '评估练习表现'],
        ['chart.validate', '检查图表'],
        ['reference.compare', '对比示范与复练'],
        ['memory.update', '保存练习与记忆']
      ]
)
const completed = computed(
  () =>
    stages.value.filter(([id]) => ['completed', 'warning'].includes(step(id)?.status || '')).length
)
const diagram = ref<HTMLElement | null>(null)
const connections = ref<{ d: string; status: string }[]>([])
const diagramSize = ref('0 0 1 1')
const marker = computed(() => (props.teaching ? 'coach-edge-arrow' : 'analysis-edge-arrow'))
const stateLabels: Record<string, string> = {
  completed: '已完成',
  running: '执行中',
  warning: '局部受限',
  failed: '失败',
  skipped: '已跳过',
  pending: '等待'
}
let observer: ResizeObserver | undefined
async function drawConnections() {
  await nextTick()
  if (!diagram.value) return
  const bounds = diagram.value.getBoundingClientRect()
  if (!bounds.width) return
  const nodes = [...diagram.value.querySelectorAll('li')].map((node) =>
    node.getBoundingClientRect()
  )
  diagramSize.value = `0 0 ${bounds.width} ${bounds.height}`
  connections.value = nodes.slice(0, -1).map((node, i) => {
    const next = nodes[i + 1]
    const x1 = node.right - bounds.left,
      y1 = (node.top + node.bottom) / 2 - bounds.top
    const x2 = next.left - bounds.left,
      y2 = (next.top + next.bottom) / 2 - bounds.top
    const middle = (node.bottom + next.top) / 2 - bounds.top
    return {
      d:
        Math.abs(node.left - next.left) < 5
          ? `M${node.left + node.width / 2 - bounds.left},${node.bottom - bounds.top}V${next.top - bounds.top}`
          : Math.abs(y1 - y2) < 5
            ? `M${x1},${y1}L${x2},${y2}`
            : `M${x1},${y1}H${x1 + 6}V${middle}H${x2 - 6}V${y2}H${x2}`,
      status: ['completed', 'warning'].includes(step(stages.value[i][0])?.status || '')
        ? step(stages.value[i + 1][0])?.status === 'running'
          ? 'running'
          : step(stages.value[i][0])?.status || 'pending'
        : 'pending'
    }
  })
}
onMounted(() => {
  observer = new ResizeObserver(drawConnections)
  if (diagram.value) observer.observe(diagram.value)
  drawConnections()
})
watch(() => props.trace, drawConnections, { deep: true })
onBeforeUnmount(() => observer?.disconnect())
function step(id: string) {
  return [...props.trace].reverse().find((s) => s.id === id)
}
function duration(id: string) {
  const s = step(id)
  return s?.finished_at
    ? `${Math.max(0, s.finished_at - s.started_at).toFixed(2)}s`
    : s?.status === 'running'
      ? '执行中'
      : stateLabels[s?.status || 'pending'] || '等待'
}
</script>

<template>
  <section class="workflow" aria-label="智能体工作进度" aria-live="polite">
    <div class="flow-head">
      <div>
        <h3>{{ teaching ? '教学进度' : '录音分析进度' }}</h3>
      </div>
      <span class="flow-count">{{ completed }} / {{ stages.length }} 已处理</span>
    </div>
    <div class="flow-overview">
      <div class="flow-meter">
        <span :style="{ transform: `scaleX(${completed / stages.length})` }"></span>
      </div>
    </div>
    <div ref="diagram" class="flow-diagram">
      <svg class="connections" :viewBox="diagramSize" aria-hidden="true">
        <defs>
          <marker :id="marker" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
            <path d="M0,0L6,3L0,6" fill="currentColor" />
          </marker>
        </defs>
        <path
          v-for="(edge, i) in connections"
          :key="i"
          :d="edge.d"
          :class="edge.status"
          :marker-end="`url(#${marker})`"
        />
      </svg>
      <ol class="flow-grid">
        <li
          v-for="([id, label], index) in stages"
          :key="id"
          :class="step(id)?.status || 'pending'"
          :data-stage="id"
        >
          <span class="node-icon">{{
            step(id)?.status === 'completed'
              ? '✓'
              : ['failed', 'warning'].includes(step(id)?.status || '')
                ? '!'
                : String(index + 1).padStart(2, '0')
          }}</span>
          <div class="node-text">
            <strong>{{ label }}</strong
            ><span class="node-status">{{
              stateLabels[step(id)?.status || 'pending'] || step(id)?.status
            }}</span
            ><small v-if="step(id)?.finished_at !== undefined">{{ duration(id) }}</small>
            <small v-if="step(id)?.message" class="step-message">{{ step(id)?.message }}</small>
          </div>
        </li>
      </ol>
    </div>
  </section>
</template>

<style scoped src="./agentWorkflowPorcelain.css"></style>
