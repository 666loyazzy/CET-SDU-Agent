<script setup lang="ts">
import TeachingExplanation from '@/components/TeachingExplanation.vue'
import { computed, ref, watch } from 'vue'
import type { WordCoaching, WordFinding, WordPractice } from '@/api/wordPronunciation'

export type WordReplay = {
  source: 'recording' | 'reference' | 'resynthesis'
  start?: number
  end?: number
}
const props = defineProps<{
  practice: WordPractice
  referenceAvailable: boolean
  coaching?: WordCoaching | null
  coachBusy?: boolean
  synthesisBusy?: boolean
  synthesisUrl?: string
  disabled?: boolean
}>()
const emit = defineEmits<{ play: [clip: WordReplay]; coach: [question: string]; resynthesis: [] }>()
const result = computed(() => props.practice.result)
const score = computed(() => result.value?.score)
const selectedPhone = ref(0)
const question = ref('')
const chartMode = ref<'semitones' | 'energy_dbfs'>('semitones')
watch(
  () => props.practice.id,
  () => {
    selectedPhone.value = 0
    question.value = ''
  }
)
const phone = computed(() => result.value?.phonemes[selectedPhone.value])
const coaching = computed(() => props.coaching || result.value?.coaching)
const finite = (value: unknown): value is number =>
  typeof value === 'number' && Number.isFinite(value)
const value = (n: unknown, digits = 1) => (finite(n) ? n.toFixed(digits) : '—')
const scoreParts = computed(() => score.value?.components || [])
const radarReady = computed(
  () => scoreParts.value.length >= 3 && scoreParts.value.every((part) => finite(part.value))
)
function point(index: number, amount: number, radius = 92) {
  const angle = (index / Math.max(scoreParts.value.length, 1)) * Math.PI * 2 - Math.PI / 2
  return [
    160 + (Math.cos(angle) * radius * amount) / 100,
    145 + (Math.sin(angle) * radius * amount) / 100
  ]
}
const polygon = (amount: number) =>
  scoreParts.value.map((_, i) => point(i, amount).join(',')).join(' ')
const radar = computed(() =>
  scoreParts.value
    .map((part, i) => point(i, Math.min(100, Math.max(0, part.value ?? 0))).join(','))
    .join(' ')
)
const chartPoints = computed(() => {
  const chart = result.value?.chart
  return (chart?.time_s || []).map((time, index) => ({
    time,
    value: chart?.[chartMode.value]?.[index]
  }))
})
const referencePoints = computed(() => {
  const reference = result.value?.reference?.result
  if (!reference?.duration_s || reference.duration_s <= 0) return []
  return (reference.chart.time_s || []).map((time, index) => ({
    time: (time / reference.duration_s) * (result.value?.duration_s || 0),
    value: reference.chart[chartMode.value]?.[index]
  }))
})
const chartBounds = computed(() => {
  const values = [...chartPoints.value, ...referencePoints.value]
    .map((item) => item.value)
    .filter(finite)
  if (!values.length) return null
  const low = Math.min(...values),
    high = Math.max(...values)
  const padding = Math.max((high - low) * 0.12, 1)
  return [low - padding, high + padding]
})
function contourPath(points: { time: number; value: number | null | undefined }[]) {
  if (!chartBounds.value || !result.value?.duration_s) return ''
  const [low, high] = chartBounds.value
  let open = false
  return points
    .map((item) => {
      if (!finite(item.value) || !finite(item.time)) {
        open = false
        return ''
      }
      const x = 50 + (item.time / result.value!.duration_s) * 700
      const y = 160 - ((item.value - low) / (high - low)) * 130
      const command = open ? 'L' : 'M'
      open = true
      return `${command}${x.toFixed(2)},${y.toFixed(2)}`
    })
    .join(' ')
}
const contour = computed(() => contourPath(chartPoints.value))
const referenceContour = computed(() => contourPath(referencePoints.value))
const waveform = computed(() => {
  const duration = result.value?.duration_s
  if (!duration || duration <= 0) return ''
  return (result.value?.chart.waveform || [])
    .filter((row) => row.length >= 3 && row.every(finite))
    .map(([time, low, high]) => {
      const x = 50 + (time / duration) * 700
      return `M${x.toFixed(2)},${(40 + low * 30).toFixed(2)}V${(40 + high * 30).toFixed(2)}`
    })
    .join(' ')
})
function hasRange(start: unknown, end: unknown): start is number {
  return finite(start) && finite(end) && start >= 0 && end > start
}
function replayFinding(finding: WordFinding) {
  if (hasRange(finding.start_s, finding.end_s))
    emit('play', { source: 'recording', start: finding.start_s, end: finding.end_s! })
}
function replayPhone(source: 'recording' | 'reference') {
  if (!phone.value) return
  const start = source === 'recording' ? phone.value.start_s : phone.value.reference_start_s
  const end = source === 'recording' ? phone.value.end_s : phone.value.reference_end_s
  if (hasRange(start, end)) emit('play', { source, start, end: end! })
}
const statusLabel = (status: string) =>
  (
    ({
      matched: '接近示范',
      close: '接近示范',
      adjust: '建议复练',
      aligned: '已定位',
      uncertain: '待确认',
      unavailable: '待测量',
      missing: '待测量',
      unvoiced: '清辅音'
    }) as Record<string, string>
  )[status] || '测量记录'
const stepText = (step: NonNullable<WordCoaching['steps']>[number]) =>
  typeof step === 'string'
    ? step
    : [step.title, step.instruction || step.action || step.text].filter(Boolean).join('：')
const citedFindings = computed(() =>
  (result.value?.findings || []).filter((item) => coaching.value?.evidence_ids?.includes(item.id))
)
function ask() {
  if (!question.value.trim() || props.coachBusy || props.disabled) return
  emit('coach', question.value.trim())
}
</script>

<template>
  <section v-if="result" class="word-report" aria-label="单词跟读报告">
    <header class="wr-heading">
      <h3>{{ practice.word }} 跟读报告</h3>
      <span>{{ value(result.duration_s, 2) }} 秒</span>
    </header>
    <div v-if="practice.audio_url" class="wr-actions wr-recording">
      <button type="button" :disabled="disabled" @click="emit('play', { source: 'recording' })">回听完整录音</button>
      <a :href="practice.audio_url" :download="`${practice.word}-recording`">下载录音</a>
    </div>
    <slot name="report" />
    <div class="wr-score-layout">
      <div class="wr-score">
        <p>{{ score?.label || '单词跟读分' }}</p>
        <strong>{{ value(score?.total) }}</strong
        ><span v-if="finite(score?.total)"> / 100</span>
        <p v-if="!finite(score?.total)">等待有效测量</p>
        <p v-if="score?.reason" class="wr-reason"><TeachingExplanation :text="score.reason" question="对照示范，哪个音节差别最明显？" /></p>
        <div v-if="result.comparison?.previous_id" class="wr-comparison" aria-label="同词复练对比">
          <span>上次 {{ value(result.comparison.previous_score) }} 分</span>
          <strong v-if="finite(result.comparison.change)"
            >{{ result.comparison.change > 0 ? '+' : '' }}{{ value(result.comparison.change) }}
            <small>分</small></strong
          >
        </div>
      </div>
      <svg
        v-if="radarReady"
        class="wr-radar"
        viewBox="0 0 320 290"
        role="img"
        aria-label="各项实测得分雷达图，完整数值列于下方"
      >
        <polygon
          v-for="level in [25, 50, 75, 100]"
          :key="level"
          :points="polygon(level)"
          class="wr-grid"
        />
        <line
          v-for="(_, i) in scoreParts"
          :key="`axis-${i}`"
          x1="160"
          y1="145"
          :x2="point(i, 100)[0]"
          :y2="point(i, 100)[1]"
          class="wr-grid"
        />
        <polygon :points="radar" class="wr-radar-value" />
        <text
          v-for="(part, i) in scoreParts"
          :key="part.code"
          :x="point(i, 100, 120)[0]"
          :y="point(i, 100, 120)[1] + 5"
          text-anchor="middle"
        >
          {{ part.label }}
        </text>
      </svg>
      <p v-else class="wr-empty">各项测量结果见下方。</p>
    </div>
    <div class="wr-dimensions">
      <article v-for="part in scoreParts" :key="part.code">
        <h4>{{ part.label }}</h4>
        <strong>{{ value(part.value) }}</strong>
        <p>{{ part.detail }}</p>
      </article>
    </div>
    <details class="wr-method">
      <summary>评分方法</summary>
      <p>{{ score?.method || '按各项测量结果加权，分项说明与权重如下。' }}</p>
      <ul>
        <li v-for="part in scoreParts" :key="part.code">
          {{ part.label }}：权重 {{ part.weight }}。{{ part.detail }}
        </li>
      </ul>
      <p>评分版本 {{ score?.version }}</p>
    </details>
    <ul v-if="result.quality?.warnings?.length" class="wr-quality">
      <li v-for="warning in result.quality.warnings" :key="warning">{{ warning }}</li>
    </ul>

    <section v-if="result.phonemes?.length" class="wr-section">
      <h3>逐音素对照</h3>
      <div class="wr-phones" role="group" aria-label="选择音素">
        <button
          v-for="(item, index) in result.phonemes"
          :key="`${item.phone}-${index}`"
          type="button"
          :aria-pressed="selectedPhone === index"
          @click="selectedPhone = index"
        >
          <strong>{{ item.ipa || item.phone }}</strong
          ><span>{{ statusLabel(item.status) }}</span>
        </button>
      </div>
      <div v-if="phone" class="wr-phone-detail">
        <div>
          <strong>{{ phone.ipa || phone.phone }}</strong
          ><span>{{ value(phone.start_s, 2) }}–{{ value(phone.end_s, 2) }} 秒</span>
        </div>
        <dl>
          <div>
            <dt>时长 / 示范</dt>
            <dd>{{ value(phone.duration_ratio, 2) }} 倍</dd>
          </div>
          <div>
            <dt>音色距离</dt>
            <dd>{{ value(phone.spectral_distance, 3) }}</dd>
          </div>
        </dl>
        <div class="wr-actions">
          <button
            type="button"
            :disabled="disabled || !practice.audio_url || !hasRange(phone.start_s, phone.end_s)"
            @click="replayPhone('recording')"
          >
            听我的这一段</button
          ><button
            type="button"
            :disabled="
              disabled ||
              !referenceAvailable ||
              !hasRange(phone.reference_start_s, phone.reference_end_s)
            "
            @click="replayPhone('reference')"
          >
            听示范音素
          </button>
        </div>
      </div>
    </section>

    <section v-if="waveform || contour || referenceContour" class="wr-section">
      <div class="wr-heading">
        <h3>录音走势</h3>
        <div class="wr-actions">
          <button
            type="button"
            :aria-pressed="chartMode === 'semitones'"
            @click="chartMode = 'semitones'"
          >
            音高</button
          ><button
            type="button"
            :aria-pressed="chartMode === 'energy_dbfs'"
            @click="chartMode = 'energy_dbfs'"
          >
            音量
          </button>
        </div>
      </div>
      <p v-if="referenceContour" class="wr-legend">
        <span>我的录音</span><span>示范 · 按录音总时长对齐</span>
      </p>
      <svg
        v-if="(contour || referenceContour) && chartBounds"
        class="wr-contour"
        viewBox="0 0 800 200"
        role="img"
        :aria-label="
          chartMode === 'semitones' ? '录音与示范相对音高，单位半音' : '录音与示范音量，单位 dBFS'
        "
      >
        <line x1="50" x2="750" y1="160" y2="160" class="wr-grid" />
        <text x="50" y="18">{{ chartMode === 'semitones' ? '半音' : 'dBFS' }}</text>
        <text x="42" y="36" text-anchor="end">{{ value(chartBounds[1], 0) }}</text>
        <text x="42" y="164" text-anchor="end">{{ value(chartBounds[0], 0) }}</text>
        <path v-if="referenceContour" :d="referenceContour" class="wr-reference-line" />
        <path :d="contour" class="wr-line" />
        <text x="50" y="190">0 秒</text>
        <text x="750" y="190" text-anchor="end">{{ value(result.duration_s, 2) }} 秒</text>
      </svg>
      <p v-else class="wr-empty">这一项暂无有效测量点。</p>
      <svg
        v-if="waveform"
        class="wr-waveform"
        viewBox="0 0 800 85"
        role="img"
        aria-label="录音实际振幅波形"
      >
        <line x1="50" x2="750" y1="40" y2="40" class="wr-grid" />
        <path :d="waveform" class="wr-line" />
      </svg>
    </section>

    <section class="wr-section">
      <h3>下一遍这样练</h3>
      <div v-for="finding in result.findings" :key="finding.id" class="wr-finding">
        <h4>{{ finding.label }}</h4>
        <p>{{ finding.evidence }}</p>
        <strong>{{ finding.action }}</strong>
        <button
          v-if="hasRange(finding.start_s, finding.end_s)"
          type="button"
          :disabled="disabled || !practice.audio_url"
          @click="replayFinding(finding)"
        >
          回听这一处
        </button>
      </div>
      <div v-if="coaching" class="wr-coaching">
        <p>{{ coaching.summary }}</p>
        <ol v-if="coaching.steps?.length">
          <li v-for="(step, index) in coaching.steps" :key="index">{{ stepText(step) }}</li>
        </ol>
        <div class="wr-actions">
          <button
            v-for="finding in citedFindings"
            :key="finding.id"
            type="button"
            :disabled="disabled || !practice.audio_url || !hasRange(finding.start_s, finding.end_s)"
            @click="replayFinding(finding)"
          >
            回听依据：{{ finding.label }}
          </button>
        </div>
      </div>
      <form class="wr-question" @submit.prevent="ask">
        <label :for="`word-coach-${practice.id}`">询问这次发音</label>
        <div>
          <input
            :id="`word-coach-${practice.id}`"
            v-model="question"
            maxlength="600"
            placeholder="这个音应该怎样调整？"
            :disabled="coachBusy || disabled"
          /><button type="submit" :disabled="coachBusy || disabled || !question.trim()">
            {{ coachBusy ? '正在整理建议…' : '提问' }}
          </button>
        </div>
      </form>
      <div class="wr-resynthesis">
        <div>
          <h4>用我的声音示范</h4>
          <p>听一遍调整后的重音与节奏，再跟读一次。</p>
        </div>
        <button
          type="button"
          :disabled="disabled || synthesisBusy || result.resynthesis?.available === false"
          @click="emit('resynthesis')"
        >
          {{ synthesisBusy ? '正在生成…' : synthesisUrl ? '重新生成示范' : '生成练习示范' }}</button
        ><template v-if="synthesisUrl"
          ><button
            type="button"
            :disabled="disabled"
            @click="emit('play', { source: 'resynthesis' })"
          >
            播放示范</button
          ><a :href="synthesisUrl" :download="`${practice.word}-practice.wav`"
            >下载示范</a
          ></template
        >
      </div>
      <slot name="synthesis" />
    </section>
  </section>
</template>

<style scoped src="./wordPronunciationReport.css"></style>
