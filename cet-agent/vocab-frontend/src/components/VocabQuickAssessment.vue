<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { answerAssessment, getLatestAssessment, startAssessment, updateAssessmentMemory, type AssessmentBook, type VocabularyAssessment, type VocabularyMemory } from '@/api/vocabAssessment'

const props = defineProps<{ book: AssessmentBook }>()
const emit = defineEmits<{ updated: [] }>()
const assessment = ref<VocabularyAssessment | null>(null)
const memory = ref<VocabularyMemory | null>(null)
const open = ref(false)
const busy = ref(false)
const error = ref('')
let revision = 0
let requestId = ''
const result = computed(() => assessment.value?.result)
const recent = computed(() => memory.value?.latest_estimate)
const question = computed(() => assessment.value?.question)
const steps = ['词库抽样', '词义辨认', '熟词复核', '学习记忆']
const stepIndex = computed(() => assessment.value?.status === 'completed' ? 4 : assessment.value?.progress.phase === 'confirmation' ? 2 : assessment.value ? 1 : 0)
const number = (value: number) => value.toLocaleString('zh-CN')
const rangeStyle = computed(() => {
  if (!result.value) return {}
  const { estimate, domain } = result.value
  return { left: `${estimate.lower / domain.size * 100}%`, width: `${(estimate.upper - estimate.lower) / domain.size * 100}%` }
})

watch(() => props.book, async () => {
  const version = ++revision
  open.value = false; assessment.value = null; memory.value = null; error.value = ''; requestId = ''; busy.value = true
  try {
    const data = await getLatestAssessment(props.book)
    if (version !== revision) return
    assessment.value = data.assessment; memory.value = data.memory
  } catch (e) { if (version === revision) error.value = (e as Error).message }
  finally { if (version === revision) busy.value = false }
}, { immediate: true })

async function begin(fresh = false) {
  if (busy.value) return
  open.value = true
  if (!fresh && assessment.value?.status === 'in_progress') return
  const version = revision
  busy.value = true; error.value = ''
  requestId ||= crypto.randomUUID()
  try {
    const value = await startAssessment(props.book, requestId)
    if (version === revision) { assessment.value = value; requestId = '' }
  } catch (e) { if (version === revision) error.value = (e as Error).message }
  finally { if (version === revision) busy.value = false }
}

async function answer(optionId: string | null) {
  if (busy.value || !assessment.value || !question.value) return
  const version = revision
  busy.value = true; error.value = ''
  try {
    const next = await answerAssessment(assessment.value.id, question.value.id, optionId)
    if (version !== revision) return
    assessment.value = next
    if (next.status === 'completed') {
      emit('updated')
      const latest = await getLatestAssessment(props.book)
      if (version === revision) memory.value = latest.memory
    }
  } catch (e) { if (version === revision) error.value = (e as Error).message }
  finally { if (version === revision) busy.value = false }
}

async function changeMemory(update: { enabled?: boolean; skip_verified?: boolean }) {
  const version = revision
  if (busy.value) return
  busy.value = true; error.value = ''
  try {
    const value = await updateAssessmentMemory(props.book, update)
    if (version === revision) { memory.value = value; emit('updated') }
  } catch (e) { if (version === revision) error.value = (e as Error).message }
  finally { if (version === revision) busy.value = false }
}
</script>

<template>
  <section class="vqa" aria-label="词汇量快测" @keydown.stop>
    <header class="vqa-head">
      <div class="vqa-title"><span class="vqa-symbol" aria-hidden="true">Aa<span>↗</span></span><div><h2>词汇量快测</h2><p v-if="recent">上次约 {{ number(recent.estimate.value) }} 词 · {{ book === 'cet6' ? '六级' : '四级' }}词库</p><p v-else>用一小组题，找到适合你的起点。</p></div></div>
      <button v-if="!open" class="vqa-primary" :disabled="busy" @click="begin()">{{ busy ? '正在准备' : assessment?.status === 'in_progress' ? '继续快测' : '开始快测' }}</button>
      <button v-else class="vqa-quiet" @click="open = false">收起</button>
    </header>
    <div v-if="error" role="alert" class="vqa-error">{{ error }} <button v-if="!assessment" :disabled="busy" @click="begin()">重试</button></div>
    <div v-if="open" class="vqa-body">
      <ol class="vqa-steps" aria-label="快测进度"><li v-for="(step, i) in steps" :key="step" :class="{ done: i < stepIndex, active: i === stepIndex }"><span>{{ i < stepIndex ? '✓' : String(i + 1).padStart(2, '0') }}</span>{{ step }}</li></ol>
      <template v-if="question && assessment">
        <div class="vqa-progress-label"><span>{{ assessment.progress.phase === 'confirmation' ? '再确认一下熟悉的词' : '选出你知道的词义' }}</span><span>{{ assessment.progress.answered }} / {{ assessment.progress.total }}</span></div>
        <div class="vqa-progress" role="progressbar" aria-label="已完成题数" :aria-valuenow="assessment.progress.answered" :aria-valuemax="assessment.progress.total" aria-valuemin="0"><span :style="{ width: `${assessment.progress.answered / assessment.progress.total * 100}%` }" /></div>
        <div :key="question.id" class="vqa-question" :aria-busy="busy">
          <h3>{{ question.prompt }}</h3>
          <div class="vqa-options"><button v-for="(option, i) in question.options" :key="option.id" :disabled="busy" @click="answer(option.id)"><span>{{ String.fromCharCode(65 + i) }}</span>{{ option.text }}</button></div>
          <button class="vqa-unknown" :disabled="busy" @click="answer(null)">这个词还不熟悉，下一题 →</button>
        </div>
      </template>
      <div v-else-if="result" class="vqa-result" aria-live="polite">
        <div class="vqa-result-main"><div><p>{{ result.domain.label }}</p><div class="vqa-value"><span>约</span><strong>{{ number(result.estimate.value) }}</strong><span>词</span></div><p>95% 抽样区间 {{ number(result.estimate.lower) }} — {{ number(result.estimate.upper) }} 词</p></div><div class="vqa-sample"><strong>{{ result.sample_size }}</strong><span>道抽样题</span><small>另有 {{ result.confirmation_count }} 道熟词复核</small></div></div>
        <div class="vqa-range" aria-label="词汇量估计区间"><span :style="rangeStyle" /><i :style="{ left: `${result.estimate.value / result.domain.size * 100}%` }" /></div>
        <div class="vqa-range-scale"><span>0</span><span>{{ number(result.domain.size) }} 词</span></div>
        <p class="vqa-synced">{{ result.memory_synced ? '已同步学习记忆' : '本次结果已保存' }}<template v-if="result.verified_words.length"> · {{ result.verified_words.length }} 个熟词通过复核</template></p>
        <div v-if="result.verified_words.length" class="vqa-word-list"><span v-for="word in result.verified_words" :key="word">{{ word }}</span></div>
        <div class="vqa-result-actions"><button class="vqa-primary" @click="open = false; emit('updated')">继续背词 →</button><button class="vqa-quiet" :disabled="busy" @click="begin(true)">再测一次</button></div>
        <details class="vqa-method"><summary>了解这次估计</summary><p>{{ result.method.description }}</p><p>{{ result.method.interval }}</p><p>统计范围：{{ result.domain.label }}，共 {{ number(result.domain.size) }} 个可测词条。</p></details>
      </div>
      <p v-else class="vqa-preparing" role="status">正在为你抽取词目…</p>
    </div>
    <footer v-if="memory" class="vqa-memory">
      <label><input type="checkbox" :checked="memory.enabled" :disabled="busy" @change="changeMemory({ enabled: ($event.target as HTMLInputElement).checked })">同步学习记忆</label>
      <label><input type="checkbox" :checked="memory.skip_verified" :disabled="busy || !memory.enabled" @change="changeMemory({ skip_verified: ($event.target as HTMLInputElement).checked })">自动跳过已验证熟词 <span v-if="memory.verified_count">{{ memory.verified_count }}</span></label>
    </footer>
  </section>
</template>

<style scoped>
.vqa{max-width:900px;margin:18px auto 24px;background:var(--cet-surface,#fff);border:1px solid var(--cet-border,#e2e8f0);border-radius:20px;color:var(--cet-text,#26354b);overflow:hidden;isolation:isolate}
.vqa button{font:inherit;cursor:pointer}.vqa button:disabled{cursor:wait;opacity:.55}.vqa button:focus-visible,.vqa input:focus-visible,.vqa summary:focus-visible{outline:2px solid #3977d5;outline-offset:4px}
.vqa-head{display:flex;align-items:center;justify-content:space-between;gap:20px;padding:24px 28px}.vqa-title{display:flex;align-items:center;gap:18px}.vqa-title h2{margin:0;font-size:18px;font-weight:650}.vqa-title p{margin:6px 0 0;font-size:12px;color:var(--cet-muted,#67788d)}
.vqa-symbol{font:italic 38px var(--cet-serif,Georgia,serif);color:#3977d5;position:relative}.vqa-symbol>span{font:16px var(--cet-font,sans-serif);position:absolute;right:-9px;top:-5px;color:#88a7cc}.vqa-primary{padding:11px 17px;border:1px solid #3774c5;border-radius:11px;background:#3977d5;color:white;font-size:13px!important;white-space:nowrap;transition:background .2s,transform .2s}.vqa-primary:hover{background:#2863b7;transform:translateY(-1px)}.vqa-primary>span{margin-left:16px}.vqa-quiet{padding:8px 6px;border:0;background:transparent;color:var(--cet-muted,#62758b);font-size:12px!important}
.vqa-body{border-top:1px solid var(--cet-border,#e5ebf3);padding:22px 28px 26px}.vqa-steps{display:flex;list-style:none;padding:0;margin:0 0 28px;gap:16px}.vqa-steps li{display:flex;align-items:center;gap:7px;flex:1;font-size:11px;color:var(--cet-muted,#65758a);transition:color .3s}.vqa-steps li>span{width:22px;height:22px;border:1px solid #dbe4ef;border-radius:50%;display:grid;place-items:center;font-size:10px}.vqa-steps .done{color:#3977d5}.vqa-steps .done>span{background:#edf4fe;border-color:#c8ddfa}.vqa-steps .active>span{border-color:#3977d5;box-shadow:0 0 0 4px #3977d510}.vqa-progress-label{display:flex;justify-content:space-between;font-size:12px;color:var(--cet-muted,#66788c);font-variant-numeric:tabular-nums}.vqa-progress{height:3px;background:#eaf0f7;border-radius:3px;margin:10px 0 28px}.vqa-progress>span{display:block;height:100%;background:#3977d5;transition:width .35s ease;border-radius:inherit}.vqa-question{animation:vqa-enter .3s ease}.vqa-question h3{font-size:24px;line-height:1.5;margin:0 0 22px;font-weight:550;overflow-wrap:anywhere}.vqa-options{display:grid;grid-template-columns:1fr 1fr;gap:10px}.vqa-options>button{display:flex;gap:13px;align-items:center;text-align:left;min-height:64px;padding:14px 18px;border:1px solid var(--cet-border,#dfe7f1);border-radius:12px;background:var(--cet-surface,#fff);color:inherit;font-size:14px;line-height:1.6;transition:border-color .2s,background .2s}.vqa-options>button>span{color:#7892b1;font-size:11px}.vqa-options>button:hover:enabled{border-color:#8fb5e8;background:#eff5ff}.vqa-unknown{margin-top:17px;background:none;border:0;padding:10px 0;color:var(--cet-muted,#67788c);font-size:12px!important}
.vqa-result-main{display:flex;justify-content:space-between;align-items:center;gap:24px}.vqa-result-main p{font-size:12px;margin:0;color:var(--cet-muted,#66778b)}.vqa-value{display:flex;align-items:baseline;gap:10px;margin:7px 0}.vqa-value strong{font:500 50px var(--cet-font,sans-serif);letter-spacing:-2px;color:#3977d5;font-variant-numeric:tabular-nums}.vqa-value>span{font-size:12px;color:var(--cet-muted,#66778b)}.vqa-sample{display:flex;align-items:flex-end;flex-direction:column;gap:4px;font-size:12px;color:var(--cet-muted,#66778b)}.vqa-sample strong{font-size:28px;font-weight:500;color:var(--cet-text,#26354b)}.vqa-sample small{font-size:11px;margin-top:4px}.vqa-range{position:relative;height:7px;border-radius:8px;background:#edf1f6;margin:26px 0 9px}.vqa-range>span{position:absolute;height:100%;background:#bed5f5;border-radius:inherit}.vqa-range>i{position:absolute;top:-3px;width:3px;height:13px;background:#3977d5;border-radius:2px;transform:translateX(-50%)}.vqa-range-scale{display:flex;justify-content:space-between;font-size:10px;color:var(--cet-muted,#66778b)}.vqa-synced{font-size:12px;color:#3977d5;margin:22px 0 10px}.vqa-word-list{display:flex;flex-wrap:wrap;gap:8px}.vqa-word-list>span{font-size:12px;padding:5px 10px;background:#f1f5fb;border-radius:7px}.vqa-result-actions{display:flex;align-items:center;gap:18px;margin-top:23px}.vqa-method{margin-top:20px;font-size:11px;color:var(--cet-muted,#67788c);line-height:1.8}.vqa-method summary{cursor:pointer}.vqa-memory{display:flex;flex-wrap:wrap;gap:20px;padding:14px 28px;background:var(--cet-bg-secondary,#f8fafd);font-size:11px;color:var(--cet-muted,#66788c)}.vqa-memory label{display:flex;align-items:center;gap:7px;cursor:pointer}.vqa-memory input{accent-color:#3977d5;margin:0}.vqa-memory label>span{font-variant-numeric:tabular-nums;color:#3977d5}.vqa-error{padding:0 28px 16px;color:#a34c5c;font-size:12px}.vqa-error button{border:0;background:none;color:inherit;text-decoration:underline}.vqa-preparing{font-size:13px;color:var(--cet-muted,#66788c)}
@keyframes vqa-enter{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:translateY(0)}}
@media(max-width:600px){.vqa-head,.vqa-body{padding:20px}.vqa-title{gap:12px}.vqa-symbol{font-size:30px}.vqa-title h2{font-size:16px}.vqa-title p{font-size:11px;max-width:155px}.vqa-options{grid-template-columns:1fr}.vqa-question h3{font-size:21px}.vqa-steps{gap:7px}.vqa-steps li{flex-direction:column;align-items:flex-start;font-size:10px;gap:7px}.vqa-memory{padding:14px 20px;gap:12px}.vqa-value strong{font-size:40px}.vqa-sample small{max-width:100px;text-align:right}.vqa-head .vqa-primary{padding:10px 12px}.vqa-head .vqa-primary>span{display:none}}
@media(prefers-reduced-motion:reduce){.vqa *{animation:none!important;transition:none!important}}
</style>
