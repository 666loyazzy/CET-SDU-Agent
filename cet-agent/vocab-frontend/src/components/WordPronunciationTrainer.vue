<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import type { Exercise } from '@/api/pronunciation'
import {
  wordPronunciationApi as api,
  wordTraceLabel,
  type PronunciationEntry,
  type WordBook,
  type WordCoaching,
  type WordMemory,
  type WordPractice
} from '@/api/wordPronunciation'
import { currentBook } from '@/composables/vocabSession'
import { usePronunciationRecorder } from '@/composables/usePronunciationRecorder'
import { matchingWordExercises, recordingLabel } from '@/utils/wordPronunciation'
import WordPronunciationReport, { type WordReplay } from './WordPronunciationReport.vue'
import VoiceAurora from './VoiceAurora.vue'
import VoiceReplay from './VoiceReplay.vue'

const props = defineProps<{ exercises: Exercise[]; active: boolean; book?: WordBook }>()
const emit = defineEmits<{ busy: [value: boolean]; specialty: [exerciseId?: string] }>()
const book = computed(() => props.book ?? currentBook()),
  query = ref(''),
  focus = ref<'all' | 'difficult'>('all')
const page = ref(1),
  pageSize = ref(48),
  total = ref<number | null>(null)
const words = ref<PronunciationEntry[]>([]),
  selected = ref<PronunciationEntry | null>(null)
const loading = ref(false),
  detailLoading = ref(false),
  loadError = ref(''),
  detailError = ref('')
const audioError = ref(''),
  analysisError = ref(''),
  historyError = ref('')
const history = ref<WordPractice[]>([]),
  historyTotal = ref(0),
  historyLoading = ref(false),
  historyOpening = ref(false)
const deleting = ref(''),
  deleteCandidate = ref(''),
  practice = ref<WordPractice | null>(null)
const submitting = ref(false),
  analyzing = ref(false),
  coaching = ref<WordCoaching | null>(null)
const coachBusy = ref(false),
  synthesisBusy = ref(false),
  synthesisUrl = ref('')
const memory = ref<WordMemory | null>(null),
  memoryGoal = ref(''),
  memoryBusy = ref(false)
const memoryError = ref(''),
  memoryNotice = ref(''),
  clearMemoryConfirm = ref(false)
const previewUrl = ref(''),
  fileName = ref(''),
  recordedDuration = ref(0),
  confirmed = ref(false)
const replay = ref<HTMLAudioElement | null>(null),
  slow = ref(false),
  playing = ref(''),
  preparingAudio = ref(false)
const motionPaused = ref(false)
const playbackMedia = shallowRef<HTMLAudioElement | null>(null)
const playbackArea = ref<'stage' | 'comparison' | 'report' | 'synthesis'>('stage')
let recording: Blob | null = null,
  player: HTMLAudioElement | null = null,
  disposed = false
let wordRevision = 0,
  catalogRevision = 0,
  historyRevision = 0,
  analysisRevision = 0,
  memoryRevision = 0,
  playbackRevision = 0,
  recordingRevision = 0
let catalogAbort = new AbortController(),
  wordAbort = new AbortController(),
  analysisAbort = new AbortController(),
  memoryAbort = new AbortController()
let pollTimer: ReturnType<typeof setTimeout> | undefined,
  searchTimer: ReturnType<typeof setTimeout> | undefined,
  audioTimer: ReturnType<typeof setTimeout> | undefined
const live = () => !disposed && props.active
const message = (error: unknown) =>
  error instanceof Error ? error.message : '请求未完成，请重试。'
const recorder = usePronunciationRecorder((blob) => {
  if (!live() || recordingRevision !== wordRevision) return
  acceptRecording(
    blob,
    `${selected.value?.en || 'word'}-recording.${blob.type.includes('mp4') ? 'm4a' : blob.type.includes('ogg') ? 'ogg' : 'webm'}`,
    recorder.elapsed.value
  )
})
const recordingBusy = computed(() => recorder.state.value !== 'idle')
const selectionLocked = computed(
  () =>
    recordingBusy.value ||
    submitting.value ||
    coachBusy.value ||
    synthesisBusy.value ||
    !!deleting.value ||
    historyOpening.value
)
const busy = computed(() => selectionLocked.value || analyzing.value || memoryBusy.value)
const captureLocked = computed(() => selectionLocked.value || analyzing.value)
const pageCount = computed(() =>
  total.value === null ? 0 : Math.ceil(total.value / pageSize.value)
)
const selectedIndex = computed(() =>
  words.value.findIndex((word) => word.en === selected.value?.en)
)
const matches = computed(() => matchingWordExercises(props.exercises, selected.value?.en || ''))
const label = computed(() =>
  recordingLabel(recorder.state.value, !!previewUrl.value, recorder.error.value)
)
const auroraActive = computed(() => props.active && recorder.state.value === 'recording')
const tips = computed(
  () => selected.value?.phoneme_tips || selected.value?.teaching_tips || selected.value?.tips || []
)
const traces = computed(() => practice.value?.trace || practice.value?.result?.trace || [])
const reviewWords = computed(() =>
  (memory.value?.review_words || []).map((item) =>
    typeof item === 'string' ? { word: item, book: book.value, reason: '' } : item
  ).filter(item => !item.book || item.book === book.value)
)
const patternText = computed(() => {
  const patterns = memory.value?.patterns
  if (!patterns) return []
  const labels: Record<string, string> = {
    duration: '时长',
    timing: '节奏',
    pitch: '音高',
    stress: '重音',
    spectral: '音色',
    ending: '词尾',
    vowel: '元音',
    consonant: '辅音'
  }
  return Array.isArray(patterns)
    ? patterns.map((item) => item.summary || item.label || labels[item.code || '']).filter(Boolean)
    : Object.entries(patterns)
        .filter(([key]) => labels[key])
        .map(([key, count]) => `${labels[key]}：${count}`)
})
watch(busy, (value) => emit('busy', value), { flush: 'sync' })
function stopPlayback(pausePreview = true) {
  playbackMedia.value = null
  playbackRevision++
  clearTimeout(audioTimer)
  if (player) {
    player.pause()
    player.onloadedmetadata = player.ontimeupdate = player.onended = player.onerror = null
    player.removeAttribute('src')
    player.load()
    player = null
  }
  if (pausePreview) replay.value?.pause()
  playing.value = ''
  preparingAudio.value = false
}
function previewStarted() {
  if (!replay.value || replay.value.paused) return
  if (!live() || recordingBusy.value) {
    replay.value?.pause()
    return
  }
  stopPlayback(false)
  playbackArea.value = 'comparison'
  playbackMedia.value = replay.value
  audioError.value = ''
}
async function playRecording() {
  const audio = replay.value
  if (!audio || !live() || recordingBusy.value) return
  const url = previewUrl.value
  try {
    audio.currentTime = 0
    await audio.play()
  } catch {
    if (live() && previewUrl.value === url && audio.error)
      audioError.value = '录音播放失败，请重新录制或更换文件。'
  }
}
function clearRecording() {
  if (playbackMedia.value === replay.value) playbackMedia.value = null
  replay.value?.pause()
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = ''
  recording = null
  fileName.value = ''
  recordedDuration.value = 0
  confirmed.value = false
}
function clearSynthesis() {
  if (synthesisUrl.value) URL.revokeObjectURL(synthesisUrl.value)
  synthesisUrl.value = ''
}
function stopAnalysis() {
  analysisRevision++
  analysisAbort.abort()
  analysisAbort = new AbortController()
  clearTimeout(pollTimer)
  analyzing.value = submitting.value = historyOpening.value = false
}
function resetWord() {
  wordRevision++
  historyRevision++
  wordAbort.abort()
  wordAbort = new AbortController()
  stopAnalysis()
  stopPlayback()
  clearRecording()
  clearSynthesis()
  practice.value = null
  coaching.value = null
  history.value = []
  historyTotal.value = 0
  historyLoading.value = false
  selected.value = null
  coachBusy.value = synthesisBusy.value = false
  deleteCandidate.value = deleting.value = ''
  audioError.value =
    analysisError.value =
    historyError.value =
    detailError.value =
    recorder.error.value =
      ''
}
async function loadHistory() {
  if (!selected.value || !live()) return
  const revision = ++historyRevision,
    word = selected.value.en,
    selectedBook = book.value,
    signal = wordAbort.signal
  historyLoading.value = true
  historyError.value = ''
  try {
    const data = await api.history(word, selectedBook, signal)
    if (!live() || revision !== historyRevision || signal.aborted) return
    history.value = data.items
    historyTotal.value = data.total
  } catch (error) {
    if (live() && revision === historyRevision && !signal.aborted)
      historyError.value = message(error)
  } finally {
    if (revision === historyRevision) historyLoading.value = false
  }
}
async function loadDetail() {
  if (!selected.value || !live()) return
  const revision = wordRevision,
    word = selected.value.en,
    selectedBook = book.value,
    signal = wordAbort.signal
  detailLoading.value = true
  detailError.value = ''
  try {
    const detail = await api.word(word, selectedBook, signal)
    if (live() && revision === wordRevision && !signal.aborted) selected.value = detail
  } catch (error) {
    if (live() && revision === wordRevision && !signal.aborted) detailError.value = message(error)
  } finally {
    if (revision === wordRevision) detailLoading.value = false
  }
}
function selectWord(word: PronunciationEntry) {
  if (selectionLocked.value || !live()) return
  resetWord()
  selected.value = word
  void loadDetail()
  void loadHistory()
}
async function loadCatalog() {
  if (!live()) return
  clearTimeout(searchTimer)
  const revision = ++catalogRevision
  catalogAbort.abort()
  catalogAbort = new AbortController()
  const signal = catalogAbort.signal
  loading.value = true
  loadError.value = ''
  try {
    const data = await api.catalog(
      {
        book: book.value,
        q: query.value.trim(),
        page: page.value,
        page_size: pageSize.value,
        focus: focus.value
      },
      signal
    )
    if (!live() || revision !== catalogRevision || signal.aborted) return
    words.value = data.items
    total.value = data.total
    page.value = data.page
    pageSize.value = data.page_size
    if (!selected.value && !detailLoading.value && data.items[0]) selectWord(data.items[0])
  } catch (error) {
    if (live() && revision === catalogRevision && !signal.aborted) loadError.value = message(error)
  } finally {
    if (revision === catalogRevision) loading.value = false
  }
}
function search() {
  page.value = 1
  void loadCatalog()
}
watch(query, () => {
  catalogRevision++
  catalogAbort.abort()
  clearTimeout(searchTimer)
  if (live()) searchTimer = setTimeout(search, 250)
})
function changePage(offset: number) {
  if (selectionLocked.value) return
  page.value += offset
  void loadCatalog()
}
function moveWord(offset: number) {
  const word = words.value[selectedIndex.value + offset]
  if (word) selectWord(word)
}
function playUrl(
  url: string | null | undefined,
  title: string,
  range?: WordReplay,
  rate = 1,
  area: typeof playbackArea.value = 'stage'
) {
  if (!live() || recordingBusy.value) return
  stopPlayback()
  audioError.value = ''
  if (!url) {
    audioError.value = '这段音频暂时无法播放，请稍后重试。'
    return
  }
  if (
    range?.start !== undefined &&
    (!Number.isFinite(range.start) ||
      range.start < 0 ||
      (range.end !== undefined && range.end <= range.start))
  )
    return
  const revision = playbackRevision,
    audio = new Audio(url)
  player = audio
  playbackArea.value = area
  playbackMedia.value = audio
  audio.playbackRate = rate
  audio.preload = 'auto'
  preparingAudio.value = true
  const valid = () => live() && revision === playbackRevision
  const fail = () => {
    if (valid()) {
      stopPlayback()
      audioError.value = '音频播放失败，请检查连接后重试。'
    }
  }
  let started = false
  const start = async () => {
    if (started || !valid()) return
    started = true
    try {
      if (range?.start !== undefined) {
        if (Number.isFinite(audio.duration) && range.start >= audio.duration)
          throw new Error('range')
        audio.currentTime = range.start
      }
      await audio.play()
      if (!valid()) {
        audio.pause()
        return
      }
      clearTimeout(audioTimer)
      preparingAudio.value = false
      playing.value = title
    } catch {
      fail()
    }
  }
  audio.onerror = fail
  audio.onended = () => {
    if (!valid()) return
    clearTimeout(audioTimer)
    preparingAudio.value = false
    playing.value = ''
  }
  audio.ontimeupdate = () => {
    if (valid() && range?.end !== undefined && audio.currentTime >= range.end) stopPlayback()
  }
  audioTimer = setTimeout(fail, 15000)
  if (range?.start) {
    audio.onloadedmetadata = start
    if (audio.readyState >= 1) void start()
  } else void start()
}
function playStandard(area: 'stage' | 'comparison' = 'stage') {
  if (!selected.value?.reference_available) {
    audioError.value = '这个词的标准示范暂不可用，请换一个词练习。'
    return
  }
  playUrl(selected.value.reference_url, '正在播放标准示范', undefined, slow.value ? 0.75 : 1, area)
}
function playClip(clip: WordReplay) {
  const url =
    clip.source === 'reference'
      ? selected.value?.reference_url
      : clip.source === 'resynthesis'
        ? synthesisUrl.value
        : practice.value?.audio_url
  playUrl(
    url,
    clip.source === 'recording' ? '正在回听录音' : '正在播放示范',
    clip,
    clip.source === 'reference' && slow.value ? 0.75 : 1,
    clip.source === 'resynthesis' ? 'synthesis' : clip.start === undefined ? 'report' : 'stage'
  )
}
function acceptRecording(blob: Blob, name: string, duration = 0) {
  stopPlayback()
  stopAnalysis()
  clearRecording()
  clearSynthesis()
  practice.value = null
  coaching.value = null
  analysisError.value = audioError.value = ''
  recording = blob
  fileName.value = name
  recordedDuration.value = duration
  previewUrl.value = URL.createObjectURL(blob)
}
async function record() {
  if (recorder.state.value === 'recording') {
    recorder.stop()
    return
  }
  if (captureLocked.value || !selected.value || !live()) return
  stopPlayback()
  recordingRevision = wordRevision
  await recorder.start()
}
function upload(event: Event) {
  const input = event.target as HTMLInputElement,
    file = input.files?.[0]
  input.value = ''
  if (!file || captureLocked.value || !selected.value || !live()) return
  if (
    !file.size ||
    file.size > 12 * 1024 * 1024 ||
    (!file.type.startsWith('audio/') && !/\.(wav|webm|mp3|m4a|mp4|ogg|flac)$/i.test(file.name))
  ) {
    audioError.value = '请选择 12 MB 以内的音频文件。'
    return
  }
  acceptRecording(file, file.name)
}
function readDuration(event: Event) {
  const duration = (event.target as HTMLAudioElement).duration
  if (Number.isFinite(duration) && duration > 0) recordedDuration.value = duration
}
async function submit() {
  if (!recording || !confirmed.value || !selected.value || captureLocked.value || !live()) return
  stopPlayback()
  stopAnalysis()
  const revision = analysisRevision,
    signal = analysisAbort.signal,
    word = selected.value.en,
    selectedBook = book.value
  submitting.value = true
  analysisError.value = ''
  try {
    const data = await api.submit(recording, fileName.value, word, selectedBook, signal)
    if (!live() || revision !== analysisRevision || signal.aborted) return
    practice.value = {
      id: data.id,
      word,
      book: selectedBook,
      created_at: Date.now(),
      status: data.status
    }
    submitting.value = false
    analyzing.value = true
    void poll(data.id, revision, signal)
  } catch (error) {
    if (live() && revision === analysisRevision && !signal.aborted)
      analysisError.value = message(error)
  } finally {
    if (revision === analysisRevision) submitting.value = false
  }
}
async function poll(id: string, revision: number, signal: AbortSignal) {
  try {
    const data = await api.practice(id, signal)
    if (!live() || revision !== analysisRevision || signal.aborted) return
    practice.value = data
    if (data.status === 'completed' || data.status === 'failed') {
      analyzing.value = false
      if (data.status === 'failed')
        analysisError.value = data.error || '这次录音未能完成分析，请重录后再试。'
      void loadHistory()
      if (!memoryBusy.value) void loadMemory()
    } else
      pollTimer = setTimeout(() => {
        void poll(id, revision, signal)
      }, 800)
  } catch (error) {
    if (live() && revision === analysisRevision && !signal.aborted) {
      analyzing.value = false
      analysisError.value = message(error)
    }
  }
}
function resumeAnalysis() {
  if (!practice.value || !live() || selectionLocked.value) return
  const id = practice.value.id
  stopAnalysis()
  analysisError.value = ''
  analyzing.value = true
  void poll(id, analysisRevision, analysisAbort.signal)
}
async function openHistory(item: WordPractice) {
  if (selectionLocked.value || !live()) return
  stopAnalysis()
  stopPlayback()
  clearSynthesis()
  coaching.value = null
  historyOpening.value = true
  historyError.value = ''
  const revision = analysisRevision,
    signal = analysisAbort.signal
  try {
    const data = await api.practice(item.id, signal)
    if (!live() || revision !== analysisRevision || signal.aborted) return
    clearRecording()
    practice.value = data
    analysisError.value = data.error || ''
    historyOpening.value = false
    if (data.status === 'queued' || data.status === 'processing') resumeAnalysis()
  } catch (error) {
    if (live() && revision === analysisRevision && !signal.aborted)
      historyError.value = message(error)
  } finally {
    if (revision === analysisRevision) historyOpening.value = false
  }
}
async function removePractice(id: string) {
  if (selectionLocked.value || !live()) return
  const revision = wordRevision,
    signal = wordAbort.signal
  deleting.value = id
  historyError.value = ''
  try {
    await api.remove(id, signal)
    if (!live() || revision !== wordRevision || signal.aborted) return
    if (practice.value?.id === id) {
      stopAnalysis()
      stopPlayback()
      clearSynthesis()
      practice.value = null
      coaching.value = null
    }
    deleteCandidate.value = ''
    await loadHistory()
    if (!memoryBusy.value) void loadMemory()
  } catch (error) {
    if (live() && revision === wordRevision && !signal.aborted) historyError.value = message(error)
  } finally {
    if (revision === wordRevision) deleting.value = ''
  }
}
async function askCoach(question: string) {
  if (!practice.value || busy.value || !live()) return
  const revision = wordRevision,
    id = practice.value.id,
    signal = wordAbort.signal
  coachBusy.value = true
  analysisError.value = ''
  try {
    const answer = await api.coach(id, question, signal)
    if (live() && revision === wordRevision && practice.value?.id === id && !signal.aborted)
      coaching.value = answer
  } catch (error) {
    if (live() && revision === wordRevision && !signal.aborted) analysisError.value = message(error)
  } finally {
    if (revision === wordRevision) coachBusy.value = false
  }
}
async function resynthesize() {
  if (!practice.value || busy.value || !live()) return
  const revision = wordRevision,
    id = practice.value.id,
    signal = wordAbort.signal
  synthesisBusy.value = true
  analysisError.value = ''
  try {
    const audio = await api.resynthesize(id, signal)
    if (!live() || revision !== wordRevision || practice.value?.id !== id || signal.aborted) return
    stopPlayback()
    clearSynthesis()
    synthesisUrl.value = URL.createObjectURL(audio)
  } catch (error) {
    if (live() && revision === wordRevision && !signal.aborted) analysisError.value = message(error)
  } finally {
    if (revision === wordRevision) synthesisBusy.value = false
  }
}
async function loadMemory(change?: { enabled?: boolean; goal?: string; clear?: boolean }) {
  if (!live() || (memoryBusy.value && !change)) return
  const revision = ++memoryRevision
  memoryAbort.abort()
  memoryAbort = new AbortController()
  const signal = memoryAbort.signal
  memoryBusy.value = true
  memoryError.value = memoryNotice.value = ''
  try {
    const data = change ? await api.updateMemory(change, signal, book.value) : await api.memory(signal, book.value)
    if (!live() || revision !== memoryRevision || signal.aborted) return
    memory.value = data
    memoryGoal.value = data.goal
    if (change) memoryNotice.value = change.clear ? '练习记忆已清空。' : '设置已保存。'
    clearMemoryConfirm.value = false
  } catch (error) {
    if (live() && revision === memoryRevision && !signal.aborted) memoryError.value = message(error)
  } finally {
    if (revision === memoryRevision) memoryBusy.value = false
  }
}
async function openReview(item: { word: string; book?: WordBook }) {
  if (item.book && item.book !== book.value) return
  if (selectionLocked.value || !live()) return
  resetWord()
  catalogRevision++
  catalogAbort.abort()
  words.value = []
  total.value = null
  page.value = 1
  query.value = item.word
  const revision = wordRevision,
    signal = wordAbort.signal
  detailLoading.value = true
  try {
    const entry = await api.word(item.word, book.value, signal)
    if (!live() || revision !== wordRevision || signal.aborted) return
    selected.value = entry
    void loadHistory()
    void loadCatalog()
  } catch (error) {
    if (live() && revision === wordRevision && !signal.aborted) detailError.value = message(error)
  } finally {
    if (revision === wordRevision) detailLoading.value = false
  }
}
function dateLabel(value: number | string) {
  const date = new Date(typeof value === 'number' && value < 1e12 ? value * 1000 : value)
  return Number.isNaN(date.getTime())
    ? ''
    : date.toLocaleString('zh-CN', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      })
}
const statusLabel = (status: string) =>
  (
    ({
      queued: '等待分析',
      processing: '分析中',
      completed: '已完成',
      failed: '需重新录音'
    }) as Record<string, string>
  )[status] || '练习记录'
const traceStatus = (status: string) =>
  (
    ({
      pending: '等待',
      queued: '等待',
      running: '进行中',
      processing: '进行中',
      completed: '完成',
      done: '完成',
      success: '完成',
      failed: '未完成',
      skipped: '已跳过',
      warning: '需留意'
    }) as Record<string, string>
  )[status] || '处理中'
function suspend() {
  catalogRevision++
  wordRevision++
  historyRevision++
  memoryRevision++
  catalogAbort.abort()
  wordAbort.abort()
  memoryAbort.abort()
  stopAnalysis()
  stopPlayback()
  recorder.cancel()
  clearTimeout(searchTimer)
  loading.value =
    detailLoading.value =
    historyLoading.value =
    memoryBusy.value =
    coachBusy.value =
    synthesisBusy.value =
      false
  deleting.value = ''
}
function activate() {
  if (!live()) return
  wordAbort = new AbortController()
  void loadCatalog()
  if (selected.value) {
    void loadDetail()
    void loadHistory()
  }
  void loadMemory()
  if (practice.value?.status === 'queued' || practice.value?.status === 'processing')
    resumeAnalysis()
}
watch(
  () => props.active,
  (active) => (active ? activate() : suspend())
)
onMounted(activate)
onBeforeUnmount(() => {
  disposed = true
  suspend()
  clearRecording()
  clearSynthesis()
  emit('busy', false)
})
</script>

<template>
  <section
    class="word-trainer"
    :class="{ 'motion-paused': motionPaused }"
    aria-label="单词发音训练"
  >
    <div class="word-toolbar">
      <label
        >练习范围<select v-model="focus" :disabled="selectionLocked" @change="search">
          <option value="all">全部单词</option>
          <option value="difficult">待复练单词</option>
        </select></label
      >
      <form class="word-search" @submit.prevent="search">
        <label for="pronunciation-word-search">搜索单词或中文释义</label>
        <div>
          <input
            id="pronunciation-word-search"
            v-model="query"
            type="search"
            placeholder="在完整词库中查找"
            :disabled="selectionLocked"
            autocomplete="off"
          /><button type="submit" :disabled="selectionLocked">查找</button>
        </div>
      </form>
    </div>
    <div class="word-catalog-heading">
      <p v-if="total !== null">{{ total.toLocaleString() }} 个匹配单词</p>
      <span v-if="loading" role="status">正在加载词库…</span>
    </div>
    <div v-if="loadError" class="word-message" role="alert">
      {{ loadError }} <button @click="loadCatalog">重新加载</button>
    </div>
    <div v-if="!loadError" class="word-picker" aria-label="词库单词" :aria-busy="loading">
      <button
        v-for="word in words"
        :key="word.en"
        :aria-pressed="selected?.en === word.en"
        :disabled="selectionLocked || loading"
        :title="word.zh"
        @click="selectWord(word)"
      >
        <span lang="en">{{ word.en }}</span>
      </button>
      <p v-if="!loading && !words.length">没有找到匹配的单词，请换一个关键词。</p>
    </div>
    <nav v-if="pageCount > 0" class="word-pagination" aria-label="词库分页">
      <button :disabled="selectionLocked || loading || page <= 1" @click="changePage(-1)">
        上一页</button
      ><span>第 {{ page }} / {{ pageCount }} 页</span
      ><button :disabled="selectionLocked || loading || page >= pageCount" @click="changePage(1)">
        下一页
      </button>
    </nav>
    <div v-if="detailError" class="word-message" role="alert">
      {{ detailError }} <button v-if="selected" @click="loadDetail">重新加载单词</button>
    </div>
    <div
      v-if="selected"
      class="word-stage"
      :class="{
        'is-recording': recorder.state.value === 'recording',
        'is-ready': previewUrl && !recordingBusy,
        'is-requesting': recorder.state.value === 'requesting'
      }"
    >
      <div class="word-stage-top">
        <span>单词跟读</span><span>{{ book === 'cet4' ? '四级' : '六级' }}</span>
      </div>
      <div class="word-performance">
        <div class="word-copy">
          <div class="word-definition">
            <h2 lang="en">{{ selected.en }}</h2>
            <p v-if="selected.ipa" class="word-ipa" lang="en">{{ selected.ipa }}</p>
            <p>{{ selected.zh }}</p>
          </div>
          <div v-if="selected.phones?.length" class="word-phones" aria-label="单词音素">
            <span
              v-for="(phone, index) in selected.phoneme_tips?.map((tip) => tip.ipa || tip.phone) ||
              selected.phones"
              :key="index"
              >{{ phone }}</span
            >
          </div>
          <div class="sample-actions">
            <button
              class="word-primary"
              :disabled="recordingBusy || preparingAudio"
              @click="playStandard()"
            >
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 5 11 7-11 7Z" /></svg
              >{{ preparingAudio ? '准备音频…' : '听标准示范' }}</button
            ><label class="slow-toggle"
              ><input v-model="slow" type="checkbox" :disabled="recordingBusy" />慢速 0.75×</label
            >
          </div>
          <p class="audio-source">先听一遍，再完整跟读。</p>
          <details v-if="tips.length" class="word-tips">
            <summary>音素与重音提示</summary>
            <ul>
              <li v-for="(tip, index) in tips" :key="index">
                <template v-if="typeof tip === 'string'">{{ tip }}</template
                ><template v-else
                  ><strong
                    >{{ tip.ipa || tip.phone || tip.title
                    }}{{
                      tip.stress === 1 ? ' · 主重音' : tip.stress === 2 ? ' · 次重音' : ''
                    }}</strong
                  >
                  {{ tip.tip || tip.text || tip.action }}</template
                >
              </li>
            </ul>
          </details>
        </div>
        <div class="voice-instrument">
          <div v-if="props.active" class="word-aurora">
            <VoiceReplay
              v-if="playbackMedia && playbackArea === 'stage' && !recordingBusy"
              :media="playbackMedia"
              :paused="motionPaused"
            />
            <VoiceAurora
              v-else
              :active="auroraActive"
              :signal="recorder.signal?.value ?? undefined"
              :level="recorder.level.value"
              :pitch="recorder.pitch?.value"
              :paused="motionPaused"
            />
          </div>
          <button
            class="word-mic"
            :disabled="recorder.state.value !== 'recording' && captureLocked"
            :aria-label="recorder.state.value === 'recording' ? '停止单词录音' : '开始单词录音'"
            :aria-pressed="recorder.state.value === 'recording'"
            @click="record"
          >
            <svg v-if="recorder.state.value === 'recording'" viewBox="0 0 32 32" aria-hidden="true">
              <rect x="9" y="9" width="14" height="14" rx="2" /></svg
            ><svg v-else viewBox="0 0 32 32" aria-hidden="true">
              <rect x="12" y="4" width="8" height="16" rx="4" />
              <path d="M7 15v2a9 9 0 0 0 18 0v-2M16 26v4M11 30h10" /></svg
            ><span>{{
              recorder.state.value === 'recording'
                ? '停止录音'
                : recorder.state.value === 'requesting'
                  ? '等待授权'
                  : recorder.state.value === 'stopping'
                    ? '正在收取'
                    : previewUrl
                      ? '再录一次'
                      : '开始录音'
            }}</span>
          </button>
          <span class="instrument-time"
            >{{ (recordingBusy ? recorder.elapsed.value : recordedDuration).toFixed(1) }}
            <small>秒</small></span
          >
        </div>
      </div>
      <div class="recording-status">
        <strong role="status">{{ label }}</strong>
        <div
          class="voice-level"
          role="meter"
          aria-label="实时麦克风音量"
          :aria-valuenow="Math.round(recorder.level.value * 100)"
          :aria-valuemin="0"
          :aria-valuemax="100"
        >
          <i :style="{ transform: `scaleX(${recorder.level.value})` }" />
        </div>
        <button v-if="recorder.state.value === 'requesting'" @click="recorder.cancel">
          取消等待</button
        ><button
          class="motion-toggle"
          :aria-pressed="motionPaused"
          @click="motionPaused = !motionPaused"
        >
          {{ motionPaused ? '开启动效' : '暂停动效' }}
        </button>
      </div>
      <p v-if="recorder.error.value" class="word-message" role="alert">
        {{ recorder.error.value }}
      </p>
      <label class="word-upload"
        >或上传单词录音<input
          type="file"
          accept="audio/*,.flac,.m4a,.webm"
          :disabled="captureLocked"
          @change="upload"
      /></label>
      <div class="word-navigation">
        <button :disabled="selectionLocked || loading || selectedIndex <= 0" @click="moveWord(-1)">
          上一个词</button
        ><span>听示范 · 跟读 · 看反馈</span
        ><button
          :disabled="
            selectionLocked || loading || selectedIndex < 0 || selectedIndex >= words.length - 1
          "
          @click="moveWord(1)"
        >
          下一个词
        </button>
      </div>
    </div>
    <div v-if="playing || preparingAudio" class="playback-status" role="status">
      <span>{{ preparingAudio ? '正在准备音频…' : playing }}</span
      ><button @click="stopPlayback()">停止播放</button>
    </div>
    <p v-if="audioError" class="word-message" role="alert">{{ audioError }}</p>
    <section v-if="previewUrl" class="word-comparison" aria-label="单词录音对照">
      <div class="comparison-heading">
        <h3>回听与分析</h3>
        <a :href="previewUrl" :download="fileName">下载这次录音</a>
      </div>
      <div class="comparison-actions">
        <button :disabled="recordingBusy || preparingAudio" @click="playStandard('comparison')">
          播放标准示范</button
        ><button :disabled="recordingBusy" @click="playRecording">
          回听我的录音
        </button>
      </div>
      <audio
        v-show="!recordingBusy"
        ref="replay"
        :src="previewUrl"
        controls
        preload="metadata"
        aria-label="单词录音回听"
        @play="previewStarted"
        @loadedmetadata="readDuration"
        @error="audioError = '录音播放失败，请重新录制或更换文件。'"
      />
      <VoiceReplay
        v-if="playbackMedia && playbackArea === 'comparison' && !recordingBusy"
        class="comparison-wave"
        :media="playbackMedia"
        :paused="motionPaused"
      />
      <div class="word-submit">
        <label
          ><input v-model="confirmed" type="checkbox" :disabled="captureLocked" />我已完整读出
          {{ selected?.en }}</label
        ><button class="word-primary" :disabled="!confirmed || captureLocked" @click="submit">
          {{ submitting ? '正在上传…' : analyzing ? '正在分析…' : '分析这次发音' }}
        </button>
      </div>
    </section>
    <section
      v-if="practice && (analyzing || practice.status !== 'completed')"
      class="word-workflow"
      aria-label="发音分析进度"
      aria-live="polite"
    >
      <h3>{{ statusLabel(practice.status) }}</h3>
      <ol v-if="traces.length">
        <li v-for="(step, index) in traces" :key="`${step.id}-${index}`" :data-status="step.status">
          <span>{{ wordTraceLabel(step) }}</span
          ><small>{{ traceStatus(step.status) }}</small>
          <p v-if="step.message">{{ step.message }}</p>
        </li>
      </ol>
      <p v-else>已收到录音，正在等待分析结果。</p>
      <button
        v-if="!analyzing && ['queued', 'processing'].includes(practice.status)"
        :disabled="selectionLocked"
        @click="resumeAnalysis"
      >
        继续查看结果
      </button>
    </section>
    <p v-if="analysisError" class="word-message" role="alert">{{ analysisError }}</p>
    <WordPronunciationReport
      v-if="practice?.status === 'completed' && practice.result"
      :practice="practice"
      :reference-available="!!selected?.reference_available"
      :coaching="coaching"
      :coach-busy="coachBusy"
      :synthesis-busy="synthesisBusy"
      :synthesis-url="synthesisUrl"
      :disabled="busy"
      @play="playClip"
      @coach="askCoach"
      @resynthesis="resynthesize"
    >
      <template #report>
        <VoiceReplay v-if="playbackMedia && playbackArea === 'report'" :media="playbackMedia" :paused="motionPaused" />
      </template>
      <template #synthesis>
        <VoiceReplay v-if="playbackMedia && playbackArea === 'synthesis'" :media="playbackMedia" :paused="motionPaused" />
      </template>
    </WordPronunciationReport>
    <section v-if="selected" class="word-history" aria-label="单词练习历史">
      <div class="comparison-heading">
        <h3>{{ selected.en }} 的练习记录</h3>
        <span>{{ historyTotal }} 次</span
        ><button :disabled="historyLoading || selectionLocked" @click="loadHistory">
          刷新记录
        </button>
      </div>
      <p v-if="historyLoading" role="status">正在读取记录…</p>
      <div v-if="historyError" class="word-message" role="alert">{{ historyError }}</div>
      <p v-else-if="!historyLoading && !history.length" class="word-empty">
        完成一次分析后，在这里回看进步。
      </p>
      <ol>
        <li
          v-for="item in history"
          :key="item.id"
          :class="{ 'is-selected': practice?.id === item.id }"
        >
          <button class="word-history-open" :disabled="selectionLocked" @click="openHistory(item)">
            <time>{{ dateLabel(item.created_at) }}</time
            ><span>{{ statusLabel(item.status) }}</span
            ><strong>{{
              typeof item.result?.score?.total === 'number'
                ? `${item.result.score.total.toFixed(1)} 分`
                : '—'
            }}</strong></button
          ><button
            :disabled="selectionLocked"
            :aria-label="`删除 ${dateLabel(item.created_at)} 的练习`"
            @click="deleteCandidate = item.id"
          >
            删除
          </button>
          <div v-if="deleteCandidate === item.id" class="word-confirm">
            <span>删除这次练习和录音？</span
            ><button :disabled="selectionLocked" @click="removePractice(item.id)">
              {{ deleting === item.id ? '正在删除…' : '确认删除' }}</button
            ><button :disabled="!!deleting" @click="deleteCandidate = ''">取消</button>
          </div>
        </li>
      </ol>
    </section>
    <section class="word-memory" aria-label="练习记忆">
      <div class="comparison-heading">
        <div>
          <h3>我的练习记忆</h3>
          <p>{{ book === 'cet4' ? '四级' : '六级' }}词库的练习重点和复练词单独保存。</p>
        </div>
        <button
          v-if="memory"
          role="switch"
          :aria-checked="memory.enabled"
          :disabled="memoryBusy"
          @click="loadMemory({ enabled: !memory.enabled })"
        >
          {{ memory.enabled ? '记忆已开启' : '记忆已关闭' }}
        </button>
      </div>
      <p v-if="memoryBusy" role="status">正在同步…</p>
      <div v-if="memoryError" class="word-message" role="alert">
        {{ memoryError }} <button :disabled="memoryBusy" @click="loadMemory()">重试</button>
      </div>
      <p v-if="memoryNotice" role="status">{{ memoryNotice }}</p>
      <template v-if="memory">
        <form class="word-memory-goal" @submit.prevent="loadMemory({ goal: memoryGoal.trim() })">
          <label for="word-memory-goal"
            >我的练习目标<input
              id="word-memory-goal"
              v-model="memoryGoal"
              maxlength="300"
              placeholder="例如：读清词尾，练稳单词重音"
              :disabled="memoryBusy" /></label
          ><button type="submit" :disabled="memoryBusy || memoryGoal === memory.goal">
            保存目标
          </button>
        </form>
        <div v-if="reviewWords.length" class="word-review">
          <h4>待复练单词</h4>
          <div>
            <button
              v-for="(item, index) in reviewWords"
              :key="`${item.word}-${index}`"
              :disabled="selectionLocked"
              @click="openReview(item)"
            >
              <strong lang="en">{{ item.word }}</strong
              ><span v-if="item.reason">{{ item.reason }}</span>
            </button>
          </div>
        </div>
        <ul v-if="patternText.length" class="word-patterns">
          <li v-for="text in patternText" :key="text">{{ text }}</li>
        </ul>
        <details v-if="memory.facts.length" class="word-memory-facts">
          <summary>已记住的练习（{{ memory.facts.length }}）</summary>
          <ul>
            <li v-for="(fact, index) in memory.facts" :key="index">
              <template v-if="typeof fact === 'string'">{{ fact }}</template
              ><template v-else
                ><strong>{{ fact.word || fact.en }}</strong> {{ fact.summary || fact.text
                }}<span v-if="typeof fact.total === 'number'">
                  · {{ fact.total.toFixed(1) }} 分</span
                ></template
              >
            </li>
          </ul>
        </details>
        <button :disabled="memoryBusy" @click="clearMemoryConfirm = true">清空练习记忆</button>
        <div v-if="clearMemoryConfirm" class="word-confirm">
          <span>清空当前词库已记住的练习重点和复练词？</span
          ><button :disabled="memoryBusy" @click="loadMemory({ clear: true })">确认清空</button
          ><button :disabled="memoryBusy" @click="clearMemoryConfirm = false">取消</button>
        </div>
      </template>
    </section>
    <div class="word-assessment-note">
      <strong>重音与语调专项</strong>
      <div class="specialty-links">
        <template v-if="matches.length"
          ><button
            v-for="exercise in matches"
            :key="exercise.id"
            :disabled="busy"
            @click="emit('specialty', exercise.id)"
          >
            {{ exercise.title }}专项
          </button></template
        ><button v-else :disabled="busy" @click="emit('specialty')">进入重音与语调专项</button>
      </div>
    </div>
  </section>
</template>

<style scoped src="./wordPronunciationPorcelain.css"></style>
<style scoped>
.word-aurora {
  position: absolute;
  inset: 0 0 94px;
  overflow: clip;
  pointer-events: none;
}
.word-aurora > * {
  width: 100%;
  height: 100%;
}
.comparison-wave {
  margin-top: 14px;
}
</style>
