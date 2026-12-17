<script setup lang="ts">
import { trackLearning } from '@/utils/learningTrail'
import { trainingQuery } from '@/utils/trainingTarget'
import TeachingExplanation from '@/components/TeachingExplanation.vue'
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import { currentBook, bookFromLevel } from '@/composables/vocabSession'
import TopNav from '@/components/TopNav.vue'
import ProsodyChart from '@/components/ProsodyChart.vue'
import PronunciationDashboard from '@/components/PronunciationDashboard.vue'
import PronunciationGrade from '@/components/PronunciationGrade.vue'
import PronunciationCoach from '@/components/PronunciationCoach.vue'
import AudioSelection from '@/components/AudioSelection.vue'
import VoiceAurora from '@/components/VoiceAurora.vue'
import VoiceReplay from '@/components/VoiceReplay.vue'
import WordPronunciationTrainer from '@/components/WordPronunciationTrainer.vue'
import AgentWorkflow, { type Step } from '@/components/AgentWorkflow.vue'
import { usePronunciationRecorder } from '@/composables/usePronunciationRecorder'
import { speechApi, type Exercise, type Practice, type Memory } from '@/api/pronunciation'

const groups = [
  { id: 'word_stress', label: '单词重音', en: 'WORD STRESS', icon: 'Aa' },
  { id: 'sentence_stress', label: '句子重音', en: 'SENTENCE STRESS', icon: '↗' },
  { id: 'intonation', label: '语调练习', en: 'INTONATION', icon: '∿' },
  { id: 'rhythm', label: '节奏与停顿', en: 'RHYTHM', icon: 'Ⅱ' }
]
const exercises = ref<Exercise[]>([])
const selectedId = ref('present-noun')
const group = ref('word_stress')
const tab = ref<'words' | 'practice' | 'compare' | 'history'>('words')
const requestedTab = trainingQuery().get('tab')
if (requestedTab === 'practice' || requestedTab === 'compare' || requestedTab === 'history') tab.value = requestedTab
const wordBook = ref(currentBook())
const wordBusy = ref(false)
const selected = computed(() => exercises.value.find((e) => e.id === selectedId.value))
const filtered = computed(() => exercises.value.filter((e) => e.kind === group.value))
const error = ref('')
const notice = ref('')
const available = ref<boolean | null>(null)
const file = ref<Blob | null>(null)
const fileName = ref('')
const previewUrl = ref('')
const confirmed = ref(false)
const busy = ref(false)
const waited = ref(0)
const current = ref<Practice | null>(null)
const history = ref<Practice[]>([])
const memory = ref<Memory>({ enabled: true, patterns: {}, facts: [] })
const comparisonId = ref('')
const comparison = ref<Practice | null>(null)
const learnerAudio = ref<HTMLAudioElement | null>(null)
const referenceAudio = ref<HTMLAudioElement | null>(null)
const inputAudio = ref<HTMLAudioElement | null>(null)
const start = ref('')
const end = ref('')
const floor = ref(60)
const ceiling = ref(600)
const referenceId = ref('builtin')
const coachBusy = ref(false)
const alteredUrl = ref('')
const altering = ref(false)
const synthesisMode = ref<'pitch' | 'prosody'>('prosody')
const synthesisVersion = ref('')
const freshPracticeId = ref('')
let submittedId = ''
let submittedLevel = wordBook.value
let pollTimer: ReturnType<typeof setTimeout> | undefined
let waitTimer: ReturnType<typeof setInterval> | undefined
let clipTimer: ReturnType<typeof setTimeout> | undefined
let disposed = false
const result = computed(() =>
  current.value?.status === 'completed' ? current.value.result : undefined
)
const trace = computed(() => (current.value?.trace || result.value?.trace || []) as Step[])
const personalReferences = computed(() =>
  history.value.filter(
    (p) => p.is_reference && p.exercise_id === selectedId.value && p.status === 'completed'
  )
)
const comparable = computed(() =>
  history.value.filter(
    (p) =>
      p.exercise_id === selectedId.value &&
      p.status === 'completed' &&
      p.id !== current.value?.id &&
      !p.is_reference
  )
)
const pendingRecording = computed(() => recorder.state.value !== 'idle')
const locked = computed(
  () => busy.value || pendingRecording.value || coachBusy.value || altering.value
)
const statusLabels: Record<string, string> = {
  matched: '符合练习目标',
  close: '接近目标 · 回听确认',
  adjust: '建议调整',
  uncertain: '暂不判断'
}
const patternLabels: Record<string, string> = {
  word_stress: '单词重音',
  sentence_stress: '句子重音',
  intonation: '句尾语调',
  phrase_boundary: '意群停顿'
}

function receiveRecording(blob: Blob, name = '本次录音') {
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = URL.createObjectURL(blob)
  file.value = blob
  fileName.value = name
  confirmed.value = false
  start.value = ''
  end.value = ''
  error.value = ''
}
const recorder = usePronunciationRecorder(receiveRecording)
const playbackMedia = shallowRef<HTMLAudioElement | null>(null)
const playbackArea = ref('')

function endPlayback() {
  clearTimeout(clipTimer)
  playbackMedia.value?.pause()
  playbackMedia.value = null
  playbackArea.value = ''
}
function showReplay(event: Event) {
  const audio = event.target
  if (!(audio instanceof HTMLAudioElement) || !audio.dataset.replay || audio.paused) return
  if (recorder.state.value !== 'idle') {
    audio.pause()
    return
  }
  if (audio !== playbackMedia.value) playbackMedia.value?.pause()
  if ('speechSynthesis' in window) speechSynthesis.cancel()
  playbackMedia.value = audio
  playbackArea.value = audio.dataset.replay
}
function startRecording() {
  endPlayback()
  if ('speechSynthesis' in window) speechSynthesis.cancel()
  void recorder.start()
}
watch([tab, selectedId, previewUrl, () => current.value?.id], endPlayback)
watch(comparisonId, () => {
  if (playbackArea.value === 'comparison') endPlayback()
})
watch(alteredUrl, () => {
  if (playbackArea.value === 'synthesis') endPlayback()
})

function chooseExercise(id: string) {
  if (locked.value) return
  selectedId.value = id
  current.value = null
  comparison.value = null
  comparisonId.value = ''
  if (alteredUrl.value) URL.revokeObjectURL(alteredUrl.value)
  alteredUrl.value = ''
  referenceId.value = 'builtin'
  confirmed.value = false
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = ''
  file.value = null
  fileName.value = ''
  start.value = ''
  end.value = ''
  error.value = ''
  notice.value = ''
}
function chooseGroup(id: string) {
  if (locked.value || wordBusy.value) return
  if (tab.value === 'words') tab.value = 'practice'
  group.value = id
  const first = exercises.value.find((e) => e.kind === id)
  if (first) chooseExercise(first.id)
}
function openWordSpecialty(id?: string) {
  if (locked.value || wordBusy.value) return
  tab.value = 'practice'
  const exercise = exercises.value.find((item) => item.id === id)
  if (exercise) {
    group.value = exercise.kind
    chooseExercise(exercise.id)
  } else chooseGroup('word_stress')
}
function switchTab(next: typeof tab.value) {
  if (wordBusy.value || locked.value) return
  referenceAudio.value?.pause()
  inputAudio.value?.pause()
  learnerAudio.value?.pause()
  if ('speechSynthesis' in window) speechSynthesis.cancel()
  tab.value = next
}
function upload(event: Event) {
  const input = event.target as HTMLInputElement
  const candidate = input.files?.[0]
  if (candidate) {
    if (candidate.size > 12 * 1024 * 1024) error.value = '文件最多 12 MB。'
    else receiveRecording(candidate, candidate.name)
  }
  input.value = ''
}
function browserSample() {
  if (recorder.state.value !== 'idle') return
  endPlayback()
  if (!selected.value || !('speechSynthesis' in window)) {
    error.value = '浏览器朗读不可用，请播放内置示范或上传参照音。'
    return
  }
  speechSynthesis.cancel()
  const speech = new SpeechSynthesisUtterance(selected.value.text)
  speech.lang = 'en-US'
  speech.rate = 0.85
  const voice = speechSynthesis.getVoices().find((v) => v.lang === 'en-US')
  if (voice) speech.voice = voice
  speechSynthesis.speak(speech)
}
async function refresh() {
  const [practices, memories] = await Promise.all([
    speechApi<Practice[]>('/practices'),
    speechApi<Memory>('/memory')
  ])
  history.value = practices
  memory.value = memories
}
async function poll(id: string) {
  if (disposed) return
  try {
    const state = await speechApi<Practice>(`/practices/${id}`)
    if (disposed) return
    current.value = state
    if (['completed', 'failed'].includes(state.status)) {
      busy.value = false
      clearInterval(waitTimer)
      if (state.error) error.value = state.error
      if (state.status === 'completed' && id === submittedId) freshPracticeId.value = id
      await refresh()
      if (state.status === 'completed' && id === submittedId && memory.value.enabled) {
        trackLearning('pronunciation', 'complete', submittedLevel, {
          event_id: 'speech-' + id, activity_id: id, mode: 'practice', skill: 'pronunciation',
        })
      }
      return
    }
    pollTimer = setTimeout(() => poll(id), 450)
  } catch (caught) {
    busy.value = false
    clearInterval(waitTimer)
    error.value = caught instanceof Error ? caught.message : '状态读取失败。录音仍可重新提交。'
  }
}
async function submit() {
  if (!file.value || !confirmed.value || locked.value) return
  if ((start.value === '') !== (end.value === '')) {
    error.value = '请同时填写选区起止时间，或都留空。'
    return
  }
  if (
    start.value !== '' &&
    !(Number(start.value) >= 0 && Number(end.value) > Number(start.value))
  ) {
    error.value = '选区终点需要晚于起点。'
    return
  }
  busy.value = true
  error.value = ''
  notice.value = ''
  waited.value = 0
  freshPracticeId.value = ''
  current.value = null
  comparison.value = null
  comparisonId.value = ''
  const body = new FormData()
  body.set('file', file.value, 'recording.audio')
  body.set('exercise_id', selectedId.value)
  body.set('read_confirmed', 'true')
  body.set('pitch_floor', String(floor.value))
  body.set('pitch_ceiling', String(ceiling.value))
  body.set('reference_id', referenceId.value)
  if (start.value !== '') {
    body.set('start_s', start.value)
    body.set('end_s', end.value)
  }
  waitTimer = setInterval(() => waited.value++, 1000)
  try {
    const state = await speechApi<{ id: string }>('/analyses', { method: 'POST', body })
    submittedId = state.id
    submittedLevel = wordBook.value
    await poll(state.id)
  } catch (caught) {
    busy.value = false
    clearInterval(waitTimer)
    error.value = caught instanceof Error ? caught.message : '提交未完成。'
  }
}
async function openPractice(item: Practice) {
  if (locked.value) return
  freshPracticeId.value = ''
  const exercise = exercises.value.find((e) => e.id === item.exercise_id)
  if (exercise) {
    group.value = exercise.kind
    chooseExercise(exercise.id)
  }
  try {
    current.value = await speechApi<Practice>(`/practices/${item.id}`)
    tab.value = 'practice'
    error.value = current.value.error || ''
  } catch (caught) {
    error.value = (caught as Error).message
  }
}
async function restoreRecording() {
  if (!current.value || locked.value) return
  try {
    const response = await fetch(current.value.audio_url, { credentials: 'same-origin' })
    if (!response.ok) throw new Error('原录音读取失败，可能已超过保留期。')
    receiveRecording(await response.blob(), '历史录音 · 请重新确认题目与选区')
    notice.value = '原录音已载入。请回听并确认题目与选区，重新分析将保存为新记录。'
  } catch (caught) {
    error.value = (caught as Error).message
  }
}
async function removePractice(item: Practice) {
  if (!window.confirm('删除这次录音、分析和对应教学记录？')) return
  try {
    await speechApi(`/practices/${item.id}`, { method: 'DELETE' })
    if (current.value?.id === item.id) current.value = null
    await refresh()
  } catch (caught) {
    error.value = (caught as Error).message
  }
}
async function makeReference() {
  if (!current.value) return
  try {
    await speechApi(`/practices/${current.value.id}/reference`, { method: 'POST' })
    referenceId.value = current.value.id
    notice.value = '已设为本题的个人参照，后续提交可选用。'
    await refresh()
  } catch (caught) {
    error.value = (caught as Error).message
  }
}
function seek(time: number, endTime?: number) {
  const player = learnerAudio.value
  if (!player) return
  clearTimeout(clipTimer)
  player.currentTime = time
  player.play().catch(() => {
    error.value = '请先点击录音播放器，再播放片段。'
  })
  if (endTime !== undefined)
    clipTimer = setTimeout(() => player.pause(), Math.max(0.2, endTime - time) * 1000)
}
function playSelection() {
  const player = inputAudio.value
  if (!player) return
  clearTimeout(clipTimer)
  player.currentTime = Number(start.value || 0)
  player.play().catch(() => {})
  if (end.value)
    clipTimer = setTimeout(
      () => player.pause(),
      Math.max(0.2, Number(end.value) - Number(start.value || 0)) * 1000
    )
}
async function changeMemory(enabled?: boolean, clear = false) {
  try {
    memory.value = await speechApi<Memory>('/memory', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled, clear })
    })
  } catch (caught) {
    error.value = (caught as Error).message
  }
}
async function saveGoal() {
  try {
    memory.value = await speechApi<Memory>('/memory', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ goal: memory.value.goal || '' })
    })
    notice.value = '学习目标已保存；关闭记忆时不会提供给教学模型。'
  } catch (caught) {
    error.value = (caught as Error).message
  }
}
function exportData() {
  if (!result.value) return
  const chart = result.value.chart
  const content = [
    'time_s,f0_hz,relative_semitones,energy_dbfs',
    ...chart.time_s.map(
      (t, i) => `${t},${chart.f0_hz[i] ?? ''},${chart.semitones[i] ?? ''},${chart.energy_dbfs[i]}`
    )
  ].join('\n')
  const url = URL.createObjectURL(new Blob([content], { type: 'text/csv;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = `pronunciation-${current.value?.id}.csv`
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
async function alteredSample() {
  if (!current.value || altering.value) return
  const practiceId = current.value.id
  const mode = synthesisMode.value
  altering.value = true
  try {
    const body = new FormData()
    body.set('mode', mode)
    const response = await fetch(`/api/pronunciation/practices/${practiceId}/resynthesis`, {
      method: 'POST',
      body
    })
    if (!response.ok) {
      const data = await response.json().catch(() => ({}))
      throw new Error(data.detail || '当前录音不适合生成试听，请检查参照和录音质量。')
    }
    const audio = await response.blob()
    if (disposed || current.value?.id !== practiceId || synthesisMode.value !== mode) return
    clearSynthesis()
    alteredUrl.value = URL.createObjectURL(audio)
    synthesisVersion.value = response.headers.get('X-Synthesis-Skill') || ''
  } catch (caught) {
    error.value = (caught as Error).message
  } finally {
    altering.value = false
  }
}
function playReference(rate = 1) {
  if (recorder.state.value !== 'idle') return
  const player = referenceAudio.value
  if (!player) return browserSample()
  player.playbackRate = rate
  player.currentTime = 0
  player.play().catch(() => {
    error.value = '示范音播放失败，请重新点击或检查浏览器音频输出。'
  })
}
function clearSynthesis() {
  if (alteredUrl.value) URL.revokeObjectURL(alteredUrl.value)
  alteredUrl.value = ''
  synthesisVersion.value = ''
}
watch(() => current.value?.id, clearSynthesis)
watch(comparisonId, async (id) => {
  comparison.value = null
  if (!id || !result.value) return
  try {
    const item = await speechApi<Practice>(`/practices/${id}`)
    if (item.result?.comparison_key !== result.value.comparison_key) {
      notice.value = '这两次练习的参照或音高参数不同，暂不直接比较。'
      comparisonId.value = ''
      return
    }
    comparison.value = item
  } catch (caught) {
    error.value = (caught as Error).message
  }
})
onMounted(async () => {
  try {
    const catalog = await speechApi<{ exercises: Exercise[] }>('/catalog')
    exercises.value = catalog.exercises
    await refresh()
    const state = await speechApi<{ available: boolean }>('/status')
    available.value = state.available
    const unfinished = history.value.find((p) => ['queued', 'processing'].includes(p.status))
    if (unfinished) {
      const exercise = exercises.value.find((e) => e.id === unfinished.exercise_id)
      if (exercise) {
        selectedId.value = exercise.id
        group.value = exercise.kind
      }
      busy.value = true
      waitTimer = setInterval(() => waited.value++, 1000)
      await poll(unfinished.id)
    }
  } catch (caught) {
    error.value = (caught as Error).message
  }
})
onBeforeUnmount(() => {
  endPlayback()
  disposed = true
  clearTimeout(pollTimer)
  clearInterval(waitTimer)
  clearTimeout(clipTimer)
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  if (alteredUrl.value) URL.revokeObjectURL(alteredUrl.value)
  if ('speechSynthesis' in window) speechSynthesis.cancel()
})
</script>

<template>
  <TopNav
    active="pronunciation"
    :level-lock="wordBusy || locked ? '当前录音或分析结束后可切换级别' : undefined"
    @level-change="wordBook = bookFromLevel($event)"
  />
  <main class="pronunciation-page">
    <header class="page-heading">
      <div>
        <h1>英语发音训练</h1>
        <p class="intro">听示范、跟读、对比发音。</p>
      </div>
      <span class="service-status" :class="{ offline: available === false }"
        ><i />{{
          available === null ? '正在连接分析服务' : available ? '分析服务已就绪' : '声学服务未连接'
        }}</span
      >
    </header>
    <div class="page-tabs" role="tablist" aria-label="训练页面">
      <button
        v-for="item in [
          { id: 'words', label: '单词跟读' },
          { id: 'practice', label: '专项训练' },
          { id: 'compare', label: '复练对比' },
          { id: 'history', label: '练习记录' }
        ]"
        :key="item.id"
        role="tab"
        :aria-selected="tab === item.id"
        :disabled="(locked || wordBusy) && tab !== item.id"
        @click="switchTab(item.id as typeof tab)"
      >
        {{ item.label }}<span v-if="item.id === 'history'">{{ history.length }}</span>
      </button>
    </div>
    <div
      v-if="tab !== 'words' && (error || recorder.error.value)"
      class="message error"
      role="alert"
    >
      {{ error || recorder.error.value }}
    </div>
    <div v-if="tab !== 'words' && notice" class="message notice" role="status">{{ notice }}</div>
    <div v-if="tab !== 'words' && available === false" class="message notice">
      分析服务未启动。仍可录音回听；启动服务后可重新提交。
    </div>

    <div v-show="tab !== 'history'" class="training-layout">
      <aside class="training-sidebar">
        <span class="section-label">训练方向</span>
        <button
          :class="['category-button', { selected: tab === 'words' }]"
          :disabled="locked || wordBusy"
          @click="switchTab('words')"
        >
          <span class="category-icon" aria-hidden="true">Aa</span
          ><span><strong>单词跟读</strong><small>词库选词与录音对照</small></span
          ><span class="category-arrow">›</span>
        </button>
        <button
          v-for="item in groups"
          :key="item.id"
          :disabled="locked || wordBusy"
          :class="['category-button', { selected: tab !== 'words' && group === item.id }]"
          @click="chooseGroup(item.id)"
        >
          <span class="category-icon">{{ item.icon }}</span
          ><span
            ><strong>{{ item.label }}</strong
            ><small>{{ item.en }}</small></span
          ><span class="category-arrow">›</span>
        </button>
        <div class="sidebar-tip">
          <span>练习小贴士</span>
          <p>保持相同的麦克风距离和音量。先完整回听，再决定下一次要改什么。</p>
        </div>
        <div v-if="tab !== 'words'" class="memory-card">
          <div class="memory-head">
            <strong>我的练习记忆</strong
            ><input
              type="checkbox"
              aria-label="开启练习记忆"
              :checked="memory.enabled"
              @change="changeMemory(($event.target as HTMLInputElement).checked)"
            />
          </div>
          <p v-if="!memory.enabled">已关闭，不向教学模型提供历史摘要。</p>
          <p v-else-if="!Object.keys(memory.patterns).length">
            完成练习后，这里会整理可复练的问题。
          </p>
          <p v-for="(count, code) in memory.patterns" :key="code">
            {{ patternLabels[code] || code }} <strong>{{ count }} 次待调整</strong>
          </p>
          <label class="goal-label"
            >本阶段练习目标<textarea
              v-model="memory.goal"
              aria-label="发音学习目标"
              maxlength="500"
              rows="3"
              :disabled="locked"
              placeholder="例如：把重音词读清楚，避免逐词停顿"
            /></label
          ><button class="text-button" :disabled="locked" @click="saveGoal">保存学习目标</button>
          <button class="text-button" @click="changeMemory(undefined, true)">清空记忆摘要</button>
        </div>
      </aside>
      <div class="training-content" @play.capture="showReplay">
        <WordPronunciationTrainer
          :key="wordBook"
          :book="wordBook"
          v-show="tab === 'words'"
          :active="tab === 'words'"
          :exercises="exercises"
          @busy="wordBusy = $event"
          @specialty="openWordSpecialty"
        />
        <template v-if="tab !== 'words' && tab !== 'history'">
          <section v-if="selected" class="practice-card">
            <div class="card-topline">
              <span class="exercise-badge">{{ groups.find((g) => g.id === group)?.label }}</span
              ><span class="quiet"
                >{{ filtered.findIndex((e) => e.id === selectedId) + 1 }} /
                {{ filtered.length }}</span
              >
            </div>
            <div class="exercise-options">
              <button
                v-for="exercise in filtered"
                :key="exercise.id"
                :disabled="locked"
                :class="{ active: selectedId === exercise.id }"
                @click="chooseExercise(exercise.id)"
              >
                {{ exercise.title }}
              </button>
            </div>
            <p class="exercise-context">{{ selected.context }}</p>
            <h2 lang="en">{{ selected.display }}</h2>
            <p class="exercise-tip">{{ selected.tip }}</p>
            <div class="reference-controls">
              <audio
                v-if="selected.reference_available"
                ref="referenceAudio"
                data-replay="reference"
                :key="selectedId"
                :src="`/api/pronunciation/samples/${selectedId}`"
                controls
                preload="none"
                aria-label="标准跟读合成示范"
              /><button v-else class="secondary" @click="browserSample">▷ 浏览器朗读</button
              ><span class="quiet">en-US 合成示范</span>
              <button class="text-button" @click="playReference(0.75)">▷ 标准读音 · 慢速</button>
              <button class="text-button" @click="playReference(1)">▷ 标准读音 · 常速</button>
            </div>
            <VoiceReplay v-if="tab !== 'practice' && playbackArea === 'reference' && playbackMedia" :media="playbackMedia" />
          </section>

          <section v-if="tab === 'practice'" class="record-card">
            <div class="section-title">
              <div>
                <h3>轮到你了</h3>
                <p>完整读出上方文本，单次最长 30 秒。</p>
              </div>
              <span class="record-time"
                >{{ recorder.elapsed.value.toFixed(1) }} <small>/ 30s</small></span
              >
            </div>
            <div class="record-center">
              <div class="practice-aurora">
                <VoiceReplay
                  v-if="playbackMedia && playbackArea === 'reference' && !pendingRecording"
                  :media="playbackMedia"
                />
                <VoiceAurora
                  v-else
                  :active="recorder.state.value === 'recording'"
                  :signal="recorder.signal?.value ?? undefined"
                  :level="recorder.level.value"
                  :pitch="recorder.pitch?.value"
                />
              </div>
              <template v-if="recorder.state.value === 'recording'">
                <button class="mic-button stop" aria-label="停止录音" @click="recorder.stop">
                  <span aria-hidden="true" />停止录音
                </button>
              </template>
              <div v-else>
                <button
                  class="mic-button"
                  :disabled="busy || pendingRecording || coachBusy"
                  aria-label="开始录音"
                  @click="startRecording"
                >
                  <svg width="29" height="34" viewBox="0 0 29 34" fill="none" aria-hidden="true">
                    <rect
                      x="10"
                      y="2"
                      width="9"
                      height="18"
                      rx="4.5"
                      stroke="currentColor"
                      stroke-width="2"
                    />
                    <path
                      d="M5 15v3a9.5 9.5 0 0 0 19 0v-3M14.5 28v4M9 32h11"
                      stroke="currentColor"
                      stroke-width="2"
                      stroke-linecap="round"
                    />
                  </svg>
                </button>
              </div>
              <strong role="status">{{
                recorder.state.value === 'requesting'
                  ? '等待麦克风授权…'
                  : recorder.state.value === 'recording'
                    ? '正在录音，读完后点击停止'
                    : recorder.state.value === 'stopping'
                      ? '正在收取录音…'
                      : '点击麦克风，开始这一遍'
              }}</strong>
              <div
                class="level-meter"
                role="meter"
                aria-label="实时录音音量"
                :aria-valuenow="Math.round(recorder.level.value * 100)"
                aria-valuemin="0"
                aria-valuemax="100"
              >
                <i :style="{ transform: `scaleX(${recorder.level.value})` }" />
              </div>
              <button
                v-if="recorder.state.value === 'requesting'"
                class="text-button"
                @click="recorder.cancel"
              >
                取消等待</button
              ><label class="upload-button" :class="{ disabled: locked }"
                >上传已有录音<input
                  type="file"
                  accept="audio/*,.m4a,.webm,.wav,.mp3,.ogg"
                  :disabled="locked"
                  @change="upload"
              /></label>
            </div>
            <div v-if="previewUrl" class="preview">
              <div class="preview-heading">
                <strong>{{ fileName }}</strong
                ><a :href="previewUrl" download="pronunciation-recording.audio">下载录音</a>
              </div>
              <audio
                ref="inputAudio"
                data-replay="input"
                :src="previewUrl"
                controls
                preload="metadata"
                aria-label="提交前录音回听"
              />
              <VoiceReplay v-if="playbackArea === 'input' && playbackMedia" :media="playbackMedia" />
              <AudioSelection
                v-if="file"
                v-model:start="start"
                v-model:end="end"
                :file="file"
                :disabled="locked"
                @seek="
                  (time: number) => {
                    if (inputAudio) inputAudio.currentTime = time
                  }
                "
              />
              <details>
                <summary>选区、音高范围与参照</summary>
                <div class="options-grid">
                  <label
                    >起点（秒）<input
                      v-model="start"
                      type="number"
                      min="0"
                      step=".01"
                      placeholder="自动"
                      :disabled="busy" /></label
                  ><label
                    >终点（秒）<input
                      v-model="end"
                      type="number"
                      min=".2"
                      step=".01"
                      placeholder="自动"
                      :disabled="busy" /></label
                  ><label
                    >音高下限（Hz）<input
                      v-model.number="floor"
                      type="number"
                      min="50"
                      max="999"
                      :disabled="busy" /></label
                  ><label
                    >音高上限（Hz）<input
                      v-model.number="ceiling"
                      type="number"
                      min="51"
                      max="1000"
                      :disabled="busy"
                  /></label>
                </div>
                <button class="text-button" @click="playSelection">▷ 回听所选片段</button
                ><label class="reference-select"
                  >本次参照<select v-model="referenceId" :disabled="busy">
                    <option value="builtin">内置合成示范</option>
                    <option value="none">只分析本人录音</option>
                    <option v-for="p in personalReferences" :key="p.id" :value="p.id">
                      个人参照 · {{ new Date(p.created_at * 1000).toLocaleString() }}
                    </option>
                  </select></label
                >
              </details>
              <label class="confirm-recording"
                ><input
                  v-model="confirmed"
                  type="checkbox"
                  :disabled="busy"
                />我已回听，确认读的是当前题目。</label
              ><button class="primary submit" :disabled="!confirmed || locked" @click="submit">
                {{ busy ? `正在分析 · ${waited}s` : '分析这次录音 →' }}
              </button>
            </div>
          </section>

          <AgentWorkflow :trace="trace" :busy="busy" />
          <div v-if="busy" class="waiting-message" role="status">
            正在分析录音，已等待 {{ waited }} 秒。刷新后可继续查看。
          </div>
          <section v-if="current?.status === 'failed'" class="evidence-panel">
            <h3>原录音仍然保留</h3>
            <p>{{ current.error }}</p>
            <audio :src="current.audio_url" data-replay="failed" controls preload="none" aria-label="失败练习原录音" />
            <VoiceReplay v-if="playbackArea === 'failed' && playbackMedia" :media="playbackMedia" />
            <button class="secondary" :disabled="locked" @click="restoreRecording">
              载入原录音重新分析
            </button>
          </section>
          <template v-if="result && current">
            <PronunciationGrade :result="result" :practice-id="current.id" :history="history" />
            <section
              v-if="result.alignment && result.alignment.status !== 'aligned'"
              class="alignment-warning"
              role="status"
            >
              <strong>词语定位未完成</strong>
              <p>{{ result.alignment.message }}</p>
            </section>
            <section class="result-overview">
              <div class="section-title">
                <div>
                  <span class="section-label">YOUR PRACTICE</span>
                  <h3>这一遍的练习反馈</h3>
                </div>
                <button class="text-button art-link" @click="exportData">导出声学 CSV</button>
              </div>
              <div class="metric-grid">
                <article v-for="metric in result.metrics" :key="metric.code">
                  <span>{{ metric.label }}</span
                  ><strong
                    >{{ metric.value ?? '—' }} <small>{{ metric.unit }}</small></strong
                  ><span :class="['assessment', metric.state]">{{
                    statusLabels[metric.state]
                  }}</span>
                </article>
                <article>
                  <span>实际选区时长</span
                  ><strong
                    >{{ (result.selection.end_s - result.selection.start_s).toFixed(2) }}
                    <small>秒</small></strong
                  >
                </article>
                <article>
                  <span>相对音域跨度</span
                  ><strong>{{ result.features.pitch_range_st }} <small>半音</small></strong
                  ><span class="quiet">本次有效音高的 P10–P90</span>
                </article>
              </div>
              <div class="result-playback">
                <label
                  >你的录音<audio
                    ref="learnerAudio"
                    data-replay="result"
                    :src="current.audio_url"
                    controls
                    preload="metadata" /></label
                ><label v-if="result.reference"
                  >{{ result.reference.label
                  }}<audio :src="result.reference.audio_url" data-replay="result" controls preload="none"
                /></label>
              </div>
              <VoiceReplay v-if="playbackArea === 'result' && playbackMedia" :media="playbackMedia" />
              <button
                class="text-button"
                :disabled="result.alignment?.status === 'unavailable'"
                @click="makeReference"
              >
                将这次录音设为个人参照
              </button>
            </section>
            <section class="comparison-picker">
              <label
                >与前一次复练对比<select v-model="comparisonId">
                  <option value="">显示本次示范参照</option>
                  <option v-for="p in comparable" :key="p.id" :value="p.id">
                    {{ new Date(p.created_at * 1000).toLocaleString() }}
                  </option>
                </select></label
              >
              <audio
                v-if="comparison"
                :src="comparison.audio_url"
                data-replay="comparison"
                controls
                aria-label="历史复练录音"
              />
              <VoiceReplay v-if="playbackArea === 'comparison' && playbackMedia" :media="playbackMedia" />
            </section>
            <ProsodyChart
              :result="result"
              :comparison="comparison?.result"
              :comparison-label="comparison ? '历史复练录音' : undefined"
              @seek="seek"
            />
            <PronunciationDashboard
              :key="current.id"
              :result="result"
              :practice="current"
              :history="history"
              :previous="comparison?.result"
              :tip="selected?.tip || ''"
            />
            <section v-if="result.reference" class="syllable-panel">
              <div class="section-title">
                <h3>用我的声音，听参照韵律</h3>
                <select
                  v-model="synthesisMode"
                  aria-label="原声重合成模式"
                  :disabled="altering"
                  @change="clearSynthesis"
                >
                  <option value="prosody">音高＋时长节奏＋相对轻重</option>
                  <option value="pitch">仅调整音高，保留原节奏</option>
                </select>
                <button
                  class="secondary"
                  :disabled="altering || result.quality.octave_jumps > 0 || !result.words.length"
                  @click="alteredSample"
                >
                  {{ altering ? '正在生成…' : '生成原声韵律示范' }}
                </button>
              </div>
              <p v-if="!result.words.length" class="quiet">请先完成词语定位，再生成韵律示范。</p>
              <audio
                v-if="alteredUrl"
                :src="alteredUrl"
                data-replay="synthesis"
                controls
                style="width: 100%"
                aria-label="本人音色韵律重合成试听"
              />
              <VoiceReplay v-if="playbackArea === 'synthesis' && playbackMedia" :media="playbackMedia" />
              <p v-if="alteredUrl" class="quiet">
                <a :href="alteredUrl" :download="`own-voice-${current.id}.wav`"
                  >下载原声重合成 WAV</a
                >
              </p>
            </section>
            <section v-if="result.syllables.length" class="syllable-panel">
              <h3>音节线索对照</h3>
              <div class="syllable-grid">
                <button
                  v-for="(syllable, index) in result.syllables"
                  :key="index"
                  @click="seek(syllable.start_s, syllable.end_s)"
                >
                  <strong>{{ syllable.label }}</strong
                  ><span>元音时长 {{ syllable.duration_s }}s</span
                  ><span>相对音量 {{ syllable.energy_dbfs }} dBFS</span
                  ><i :style="{ width: `${Math.min(100, syllable.duration_s * 300)}%` }" />
                </button>
              </div>
              <p class="quiet">点击音节回听。</p>
            </section>
            <section class="evidence-panel">
              <h3>把建议落到具体片段</h3>
              <article v-for="(finding, i) in result.findings" :key="i">
                <button class="play-clip" @click="seek(finding.start_s, finding.end_s)">
                  ▷ {{ finding.start_s.toFixed(2) }}–{{ finding.end_s.toFixed(2) }}s
                </button>
                <div>
                  <p>{{ finding.evidence }}</p>
                  <TeachingExplanation :text="finding.suggestion" question="回听这个片段，你想先调整哪里？" />
                </div>
              </article>
              <details>
                <summary>录音质量</summary>
                <p v-for="warning in result.quality.warnings" :key="warning">{{ warning }}</p>
              </details>
            </section>
          </template>
          <div v-else-if="tab === 'compare'" class="empty-state">
            <span>↔</span>
            <h3>从一次完整练习开始</h3>
            <p>完成分析后，可以对比示范与自己前后两次的变化。</p>
            <button class="secondary" @click="tab = 'practice'">开始专项训练</button>
          </div>
          <PronunciationCoach
            :key="`${selectedId}-${result ? current?.id : 'general'}`"
            :exercise-id="selectedId"
            :practice-id="result ? current?.id : undefined"
            :auto-feedback="!!result && freshPracticeId === current?.id"
            :disabled="busy || pendingRecording"
            @busy="coachBusy = $event"
          />
        </template>
      </div>
    </div>

    <section v-if="tab === 'history'" class="history-panel">
      <div class="section-title">
        <div>
          <h2>每一遍，都留下依据</h2>
          <p>练习记录保存在当前浏览器会话中，录音保留 30 天。</p>
        </div>
        <button class="secondary" @click="refresh">刷新记录</button>
      </div>
      <div v-if="!history.length" class="empty-state">
        <span>◷</span>
        <h3>还没有练习记录</h3>
        <p>选一道短句，开始第一遍。</p>
        <button class="primary" @click="tab = 'practice'">去练习</button>
      </div>
      <article v-for="item in history" :key="item.id" class="history-item">
        <div>
          <span class="section-label">{{ new Date(item.created_at * 1000).toLocaleString() }}</span>
          <h3>{{ exercises.find((e) => e.id === item.exercise_id)?.title || item.exercise_id }}</h3>
          <span class="quiet"
            >{{ item.is_reference ? '个人参照 · ' : ''
            }}{{
              item.status === 'completed'
                ? '分析已完成'
                : item.status === 'failed'
                  ? item.error
                  : '分析中'
            }}</span
          >
        </div>
        <div class="history-actions">
          <button class="secondary" :disabled="locked" @click="openPractice(item)">查看练习</button
          ><button
            class="text-button danger"
            :disabled="locked || ['queued', 'processing'].includes(item.status)"
            @click="removePractice(item)"
          >
            删除
          </button>
        </div>
      </article>
    </section>
  </main>
</template>

<style scoped src="./pronunciationPorcelain.css"></style>
<style scoped>
.practice-aurora {
  width: min(100%, 560px);
  height: clamp(186px, 24vw, 250px);
  overflow: clip;
  pointer-events: none;
}
.practice-aurora > * {
  width: 100%;
  height: 100%;
}
.record-center .mic-button.stop {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  width: 165px;
  height: 50px;
  border-radius: 15px;
  font: inherit;
  font-weight: 500;
}
.mic-button.stop > span {
  width: 12px;
  height: 12px;
  border-radius: 2px;
  background: currentColor;
}
</style>
