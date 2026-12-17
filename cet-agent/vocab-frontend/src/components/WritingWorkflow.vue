<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { WritingFlow } from '@/utils/writingFlow'
import LearningModel from './LearningModel.vue'
import { motionAllowed } from '@/composables/studyMotion'
const props = defineProps<{
  flow: WritingFlow
  running: boolean
  error: string
  finished: boolean
}>()
const nodes = [
  { id: 'precheck', title: '输入检查', note: '题目 · 语言 · 字数', x: 1, y: 1, mark: '01' },
  { id: 'calibrate', title: '评分标准', note: 'CET 档位校准', x: 2, y: 1, mark: '02' },
  { id: 'strict_rater', title: '严格评审组', note: '3 位评审独立打分', x: 3, y: 1, mark: 'A' },
  { id: 'lenient_rater', title: '宽松评审组', note: '3 位评审独立打分', x: 3, y: 2, mark: 'B' },
  {
    id: 'reliability_gate',
    title: '一致性检查',
    note: '分数分散度与组间分歧',
    x: 4,
    y: 1,
    mark: '03'
  },
  {
    id: 'additional_scoring',
    title: '追加评审',
    note: '每组补充 2 次后再检查',
    x: 4,
    y: 2,
    mark: '+'
  },
  { id: 'fuse', title: '一致性融合', note: '意见稳定时直接融合', x: 5, y: 1, mark: '≈' },
  { id: 'score_dimensions', title: '五维报告', note: '最终评分与改进建议', x: 6, y: 1, mark: '✓' },
  { id: 'invalid', title: '输入复查', note: '题目与正文复查', x: 1, y: 2, mark: '!' },
  { id: 'dispatch_review', title: '争议复核', note: '分歧持续时并行取证', x: 1, y: 3, mark: '04' },
  { id: 'language_evidence', title: '语言专家', note: '词汇与语法证据', x: 2, y: 3, mark: 'Aa' },
  { id: 'task_content_evidence', title: '内容专家', note: '任务完成与论据', x: 3, y: 3, mark: '≡' },
  { id: 'coherence_evidence', title: '连贯性专家', note: '结构与衔接证据', x: 4, y: 3, mark: 'S' },
  { id: 'critic', title: '批评者复核', note: '检查证据与结论', x: 5, y: 3, mark: '05' },
  { id: 'chief_examiner', title: '主考官裁决', note: '综合专家证据定分', x: 6, y: 3, mark: '06' }
]
const edgePairs = [
  ['precheck', 'calibrate'],
  ['precheck', 'invalid'],
  ['calibrate', 'strict_rater'],
  ['calibrate', 'lenient_rater'],
  ['strict_rater', 'reliability_gate'],
  ['lenient_rater', 'reliability_gate'],
  ['reliability_gate', 'fuse'],
  ['reliability_gate', 'additional_scoring'],
  ['additional_scoring', 'reliability_gate'],
  ['reliability_gate', 'dispatch_review'],
  ['dispatch_review', 'language_evidence'],
  ['dispatch_review', 'task_content_evidence'],
  ['dispatch_review', 'coherence_evidence'],
  ['language_evidence', 'critic'],
  ['task_content_evidence', 'critic'],
  ['coherence_evidence', 'critic'],
  ['critic', 'chief_examiner'],
  ['chief_examiner', 'score_dimensions'],
  ['fuse', 'score_dimensions']
]
const reviewNodes = [
  'dispatch_review',
  'language_evidence',
  'task_content_evidence',
  'coherence_evidence',
  'critic',
  'chief_examiner'
]
function state(id: string) {
  if (props.flow.waiting.includes(id)) return props.error ? 'interrupted' : 'active'
  if (props.flow.completed.includes(id)) return id === 'invalid' ? 'invalid' : 'completed'
  if (
    props.finished ||
    props.flow.route === 'invalid' ||
    (props.flow.route === 'fusion' && reviewNodes.includes(id)) ||
    (props.flow.route === 'review' && id === 'fuse')
  )
    return 'skipped'
  return 'pending'
}
const labels: Record<string, string> = {
  pending: '等待',
  active: '评审中',
  completed: '完成',
  skipped: '未执行',
  interrupted: '已中断',
  invalid: '未通过'
}
const status = computed(() =>
  props.error
    ? '评审中断'
    : props.finished
      ? props.flow.route === 'invalid'
        ? '需修改输入'
        : '报告已完成'
      : props.running
        ? '协作评审中'
        : '准备就绪'
)
const selected = ref<string | null>(null)
const zoom = ref(1)
const motionPaused = ref(false)
const layerModels = ['reviewers', 'balance', 'report'] as const
const inspecting = ref<number | null>(null)
function reviewing(ids: string[]) {
  return props.running && !props.error && ids.some(id => state(id) === 'active')
}
const artworkBase = `${import.meta.env.BASE_URL}illustrations/review/`
function artwork(id: string) {
  if (id === 'score_dimensions') return 'report'
  if (['reliability_gate', 'additional_scoring', 'fuse', 'critic', 'chief_examiner'].includes(id)) return 'balance'
  if (id.includes('rater') || id.includes('evidence') || id === 'dispatch_review') return 'reviewers'
  return 'manuscript'
}
const selectedNode = computed(() => nodes.find((node) => node.id === selected.value))
const layers = [
  { name: '独立评分', ids: ['precheck', 'calibrate', 'strict_rater', 'lenient_rater'] },
  { name: '分歧路由', ids: ['reliability_gate', 'additional_scoring', 'fuse'] },
  {
    name: '专家仲裁',
    ids: [
      'dispatch_review',
      'language_evidence',
      'task_content_evidence',
      'coherence_evidence',
      'critic',
      'chief_examiner',
      'score_dimensions'
    ]
  }
]
const layerCount = (ids: string[]) => ids.filter((id) => props.flow.completed.includes(id)).length
const layerSkipped = (ids: string[]) => ids.filter((id) => state(id) === 'skipped').length
const layerTotal = (ids: string[]) => ids.length - layerSkipped(ids)
const layerProgress = (ids: string[]) => (layerTotal(ids) ? layerCount(ids) / layerTotal(ids) : 0)
const canvas = ref<HTMLElement | null>(null)
const size = ref('0 0 1000 440')
const edges = ref<{ from: string; to: string; d: string }[]>([])
let observer: ResizeObserver | undefined
async function draw() {
  await nextTick()
  if (!canvas.value) return
  const root = canvas.value.getBoundingClientRect()
  if (!root.width) return
  const boxes = new Map(
    Array.from(canvas.value.querySelectorAll<HTMLElement>('[data-node]')).map((el) => [
      el.dataset.node!,
      el.getBoundingClientRect()
    ])
  )
  size.value = `0 0 ${root.width} ${root.height}`
  edges.value = edgePairs.map(([from, to]) => {
    const a = boxes.get(from)!,
      b = boxes.get(to)!
    const x1 = a.right - root.left,
      y1 = a.top + a.height / 2 - root.top,
      x2 = b.left - root.left,
      y2 = b.top + b.height / 2 - root.top
    let d = `M${x1},${y1}C${(x1 + x2) / 2},${y1} ${(x1 + x2) / 2},${y2} ${x2},${y2}`
    if (from === 'reliability_gate' && to === 'dispatch_review') {
      const lane = b.top - root.top - 24
      d = `M${x1},${y1}H${x1 + 12}V${lane}H${b.left + b.width / 2 - root.left}V${b.top - root.top}`
    } else if (from === 'dispatch_review') {
      const lane = a.top - root.top - 12
      d = `M${x1},${y1}H${x1 + 8}V${lane}H${b.left + b.width / 2 - root.left}V${b.top - root.top}`
    } else if (to === 'critic') {
      const lane = a.bottom - root.top + 14
      d = `M${a.left + a.width / 2 - root.left},${a.bottom - root.top}V${lane}H${x2 - 12}V${y2}H${x2}`
    } else if (from === 'chief_examiner') {
      const side = a.right - root.left + 12
      d = `M${x1},${y1}H${side}V${y2}H${b.right - root.left}`
    } else if (a.left === b.left) {
      const side = a.right - root.left + (from === 'additional_scoring' ? 14 : 8)
      d = `M${x1},${y1}H${side}V${y2}H${b.right - root.left}`
    }
    return { from, to, d }
  })
}
onMounted(() => {
  observer = new ResizeObserver(draw)
  if (canvas.value) observer.observe(canvas.value)
  draw()
})
onBeforeUnmount(() => observer?.disconnect())
watch(() => props.flow, draw, { deep: true })
watch(zoom, draw)
</script>

<template>
  <section
    class="writing-workflow"
    :class="{ 'motion-paused': motionPaused || !motionAllowed }"
    aria-label="作文多智能体协作流程"
  >
    <header class="collaboration-head">
      <div>
        <h2>多智能体协作评审</h2>
      </div>
      <span class="collaboration-status" :class="{ busy: running, failed: !!error }"
        ><i></i>{{ status }}</span
      >
    </header>
    <div class="review-layers" aria-label="分层评审进度">
      <div
        v-for="(layer, index) in layers"
        :key="layer.name"
        :class="{ illuminated: layerCount(layer.ids) > 0, evaluating: reviewing(layer.ids) }"
        @pointerenter="inspecting = index" @pointerleave="inspecting = null"
      >
        <LearningModel class="layer-art" :model="layerModels[index]" :alt="layer.name" compact interactive
          :active="!motionPaused && (reviewing(layer.ids) || inspecting === index)"
          :energy="reviewing(layer.ids) ? .6 : 0" />
        <div>
          <strong>{{ index === 2 && flow.route === 'fusion' ? '报告生成' : layer.name }}</strong>
          <span v-if="layerTotal(layer.ids)">
            {{ layerCount(layer.ids) }} / {{ layerTotal(layer.ids) }} 节点完成
          </span>
          <span v-else>本次未执行</span>
        </div>
        <svg viewBox="0 0 36 36" aria-hidden="true">
          <circle cx="18" cy="18" r="15" />
          <circle
            cx="18"
            cy="18"
            r="15"
            :stroke-dasharray="`${layerProgress(layer.ids) * 94.25} 94.25`"
          />
        </svg>
      </div>
    </div>
    <div class="workflow-legend">
      <span><i class="active"></i>评审中</span><span><i class="completed"></i>完成</span
      ><span><i></i>等待 / 未执行</span><span><i class="interrupted"></i>中断</span
      >
    </div>
    <div class="graph-tools">
      <span>评审流程</span>
      <div>
        <button type="button" :disabled="!motionAllowed" :aria-pressed="!motionPaused && motionAllowed" @click="motionPaused = !motionPaused">
          动效{{ motionPaused || !motionAllowed ? '关' : '开' }}
        </button>
        <button type="button" :disabled="zoom <= 1" @click="zoom = 1" aria-label="流程图恢复全景">
          全景</button
        ><button
          type="button"
          :disabled="zoom >= 1.25"
          @click="zoom = 1.25"
          aria-label="放大流程图"
        >
          放大 +
        </button>
      </div>
    </div>
    <div class="writing-flow-scroll" tabindex="0" aria-label="评审流程图，窄屏可横向滚动">
      <div ref="canvas" class="writing-flow-canvas" :style="{ minWidth: `${980 * zoom}px` }">
        <svg class="writing-edges" :viewBox="size" aria-hidden="true">
          <defs>
            <marker
              id="writing-edge-arrow"
              markerWidth="5"
              markerHeight="5"
              refX="5"
              refY="2.5"
              orient="auto"
            >
              <path d="M0,0L5,2.5L0,5Z" class="edge-arrow" />
            </marker>
          </defs>
          <path
            v-for="edge in edges"
            :key="`${edge.from}-${edge.to}`"
            :d="edge.d"
            marker-end="url(#writing-edge-arrow)"
            :class="{
              lit:
                state(edge.from) === 'completed' &&
                ['completed', 'active'].includes(state(edge.to)),
              traveling: state(edge.from) === 'completed' && state(edge.to) === 'active'
            }"
          />
        </svg>
        <article
          v-for="node in nodes"
          :key="node.id"
          class="writing-flow-node"
          :class="[state(node.id), { selected: selected === node.id }]"
          :data-node="node.id"
          :style="{ gridColumn: node.x, gridRow: node.y }"
          tabindex="0"
          role="button"
          :aria-label="`${node.title}，${labels[state(node.id)]}，查看节点详情`"
          :aria-pressed="selected === node.id"
          @click="selected = selected === node.id ? null : node.id"
          @keydown.enter.prevent="selected = node.id"
          @keydown.space.prevent="selected = node.id"
        >
          <div class="flow-node-top">
            <img class="flow-avatar" :src="`${artworkBase}${artwork(node.id)}.png`" alt="" width="56" height="56" />
            <span class="flow-node-state"><i v-if="state(node.id) === 'active'" class="evaluating-dot" aria-hidden="true"/>{{ labels[state(node.id)] }}</span>
          </div>
          <strong>{{ node.title }}</strong
          ><small>{{ node.note }}</small
          >
          <div v-if="flow.metrics?.[node.id]?.length" class="node-metrics" :aria-label="`${node.title}的实际结果`">
            <small v-for="metric in flow.metrics[node.id]" :key="metric.label" :class="`node-metric-${metric.kind}`"><span>{{ metric.label }}</span><b>{{ metric.value }}</b></small>
          </div>
          <span class="node-signal" aria-hidden="true"></span>
        </article>
      </div>
    </div>
    <div v-if="selectedNode" class="node-inspector" role="status">
      <div>
        <strong>{{ selectedNode.title }}</strong
        ><span>{{ selectedNode.note }}</span>
        <span v-if="flow.metrics?.[selectedNode.id]?.length" class="inspector-metrics"><small v-for="metric in flow.metrics[selectedNode.id]" :key="metric.label">{{ metric.label }} {{ metric.value }}</small></span>
      </div>
      <span
        >{{ labels[state(selectedNode.id)]
        }}{{ state(selectedNode.id) === 'pending' ? ' · 等待路由或上游结果' : '' }}</span
      ><button type="button" @click="selected = null" aria-label="关闭节点详情">×</button>
    </div>
    <footer class="collaboration-foot">
      <span>{{ flow.completed.length }} 个节点已完成</span
      ><span>{{
        flow.route === 'fusion'
          ? '当前路线：一致性融合'
          : flow.route === 'review'
            ? '当前路线：专家复核与主考官裁决'
            : flow.route === 'invalid'
              ? '当前路线：输入检查未通过'
              : ''
      }}</span>
    </footer>
  </section>
</template>

<style scoped src="./writingWorkflow.css"></style>

