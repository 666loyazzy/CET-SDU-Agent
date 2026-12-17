import { computed, ref, type ComputedRef, type Ref } from 'vue'
import { focusTimedQuestion, type ReadingClock, type TimedExam } from '@/api/timedExam'

export const readingParts = [
  { key: 'banked_cloze', type: 'banked_cloze', name: '选词填空', first: 26, count: 10 },
  { key: 'paragraph_matching', type: 'paragraph_matching', name: '长篇匹配', first: 36, count: 10 },
  { key: 'careful_one', type: 'careful_reading', name: '仔细阅读一', first: 46, count: 5 },
  { key: 'careful_two', type: 'careful_reading', name: '仔细阅读二', first: 51, count: 5 },
  { key: 'translation', type: 'translation', name: '翻译', first: 0, count: 1 }
] as const

type Part = (typeof readingParts)[number]

function targets(part: Part) {
  if (part.type === 'translation') return ['translation']
  return Array.from({ length: part.count }, (_, i) => String(part.first + i))
}

export function useExamReading(exam: Ref<TimedExam | null>, serverNow: ComputedRef<number>) {
  const clock = ref<ReadingClock>()
  const focus = computed(() => clock.value?.focus || '26')
  const activePart = computed(
    () => readingParts.find((part) => targets(part).includes(focus.value)) || readingParts[0]
  )
  const lastQuestion: Record<string, string> = {}
  const focusError = ref(false)
  let revision = 0
  let syncing = false

  function resetClock(value?: ReadingClock) {
    revision++
    syncing = false
    clock.value = value
    focusError.value = false
    for (const key of Object.keys(lastQuestion)) delete lastQuestion[key]
  }

  // A slow poll must not undo a more recent click. The server clock survives reloads.
  function syncClock(value?: ReadingClock) {
    if (!value || syncing) return
    if (!clock.value || Date.parse(value.since) >= Date.parse(clock.value.since)) {
      clock.value = value
    }
    if (focusError.value) void persistFocus()
  }

  async function persistFocus() {
    if (!exam.value?.reading || syncing || !clock.value) return
    const current = revision
    const requested = focus.value
    syncing = true
    try {
      const result = await focusTimedQuestion(exam.value.id, requested)
      if (revision !== current) return
      focusError.value = false
      if (requested === focus.value) clock.value = result.clock
    } catch {
      if (revision === current) focusError.value = true
    } finally {
      if (revision === current) {
        syncing = false
        if (requested !== focus.value) void persistFocus()
      }
    }
  }

  function selectQuestion(target: string) {
    if (!clock.value || target === focus.value || !exam.value?.reading) return
    lastQuestion[activePart.value.key] = focus.value
    const { spent_ms, since } = clock.value
    const elapsed = Math.max(0, serverNow.value - Date.parse(since))
    clock.value = {
      focus: target,
      since: new Date(serverNow.value).toISOString(),
      spent_ms: { ...spent_ms, [focus.value]: (spent_ms[focus.value] || 0) + elapsed }
    }
    void persistFocus()
  }

  function selectPart(part: Part) {
    if (part.key !== activePart.value.key) {
      selectQuestion(lastQuestion[part.key] || targets(part)[0]!)
    }
  }

  function spent(target: string) {
    if (!clock.value) return 0
    const running =
      focus.value === target ? Math.max(0, serverNow.value - Date.parse(clock.value.since)) : 0
    return (clock.value.spent_ms[target] || 0) + running
  }

  function budget(part: Part) {
    const rule = exam.value?.rules?.reading_reminders.find((r) => r.type === part.type)
    return ((rule?.minutes || 0) * 60) / (part.type === 'careful_reading' ? 2 : 1)
  }

  function partRemaining(part: Part) {
    const total = targets(part).reduce((sum, target) => sum + spent(target), 0)
    return Math.ceil(budget(part) - total / 1000)
  }

  const questionRemaining = computed(() =>
    Math.ceil(budget(activePart.value) / activePart.value.count - spent(focus.value) / 1000)
  )

  const activeSection = computed(() => {
    const part = activePart.value
    const section = exam.value?.reading?.sections.find((s) => s.type === part.type)
    if (section?.type !== 'careful_reading') return section
    const index = part.key === 'careful_one' ? 1 : 2
    return {
      ...section,
      content: { ...section.content, passages: section.content.passages.slice(index - 1, index) },
      questions: section.questions.filter((q) => q.passage_index === index)
    }
  })

  return {
    focus,
    activePart,
    activeSection,
    questionRemaining,
    partRemaining,
    focusError,
    resetClock,
    syncClock,
    selectPart,
    selectQuestion
  }
}
