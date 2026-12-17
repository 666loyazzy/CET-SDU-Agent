<script setup lang="ts">
import { computed } from 'vue'
import type { ReadingSection } from '@/api/timedExam'

const props = defineProps<{
  section: ReadingSection
  answers: Record<string, string>
  disabled: boolean
  focus?: string
}>()
const emit = defineEmits<{
  answer: [number, string]
  'focus-question': [string]
}>()

const isCloze = computed(() => props.section.type === 'banked_cloze')
const choices = computed(() =>
  isCloze.value
    ? (props.section.content.word_bank || []).map((text, index) => {
        const letter = String.fromCharCode(65 + index)
        return { letter, label: letter + '. ' + text }
      })
    : props.section.content.passages.map((p) => ({ letter: p.label, label: p.label }))
)
const visible = computed(() =>
  props.disabled
    ? props.section.questions
    : props.section.questions.filter((q) => String(q.q_no) === props.focus)
)

function pick(n: number) {
  if (!props.disabled) emit('focus-question', String(n))
}
function choose(n: number, answer: string) {
  if (!props.disabled) emit('answer', n, answer)
}
function pickOption(letter: string) {
  if (props.focus) choose(Number(props.focus), letter)
}
function splitBlanks(text: string) {
  if (!isCloze.value) return [text]
  return text
    .split(/_*\[(2[6-9]|3[0-5])\]_*|__+(2[6-9]|3[0-5])__+/g)
    .filter((part): part is string => part !== undefined)
}
</script>

<template>
  <div class="reading-paper" :class="{ 'is-preview': disabled }">
    <div class="instructions">{{ section.instruction }}</div>
    <nav v-if="!disabled" class="question-nav" aria-label="切换当前小题">
      <button
        v-for="q in section.questions"
        :key="q.id"
        type="button"
        :aria-pressed="focus === String(q.q_no)"
        :class="{ answered: answers[q.q_no] }"
        :aria-label="'第 ' + q.q_no + ' 题' + (answers[q.q_no] ? '，已选 ' + answers[q.q_no] : '')"
        @click="pick(q.q_no)"
      >
        {{ q.q_no }}<span v-if="answers[q.q_no]">{{ answers[q.q_no] }}</span>
      </button>
    </nav>
    <div :class="{ 'reading-work': !disabled }">
      <div class="source-pane" :tabindex="disabled ? undefined : 0" aria-label="阅读原文">
        <h3 v-if="section.type === 'paragraph_matching'" class="passage-heading">
          {{ section.title }}
        </h3>
        <article
          v-for="(passage, index) in section.content.passages"
          :key="index"
          class="reading-passage"
        >
          <button
            v-if="section.type === 'paragraph_matching' && !disabled"
            class="cloze-blank"
            type="button"
            :aria-label="'第 ' + focus + ' 题选择段落 ' + passage.label"
            :aria-pressed="answers[focus || ''] === passage.label"
            @click="pickOption(passage.label)"
          >
            {{ passage.label }}
          </button>
          <h3 v-else>{{ passage.label || 'Passage ' + (index + 1) }}</h3>
          <p>
            <template v-for="(part, i) in splitBlanks(passage.text)" :key="i">
              <button
                v-if="i % 2 && !disabled"
                type="button"
                class="cloze-blank"
                :aria-pressed="focus === part"
                @click="pick(Number(part))"
              >
                {{ part }} {{ answers[part] || '___' }}
              </button>
              <template v-else>{{ i % 2 ? '__' + part + '__' : part }}</template>
            </template>
          </p>
        </article>
      </div>
      <div class="task-pane">
        <div v-if="isCloze && disabled" class="word-bank">
          <span v-for="choice in choices" :key="choice.letter">{{ choice.label }}</span>
        </div>
        <div v-for="question in visible" :key="question.id" class="question-block">
          <h3>{{ question.q_no }}. {{ question.stem }}</h3>
          <div v-if="isCloze && !disabled" class="answer-bank">
            <button
              v-for="choice in choices"
              :key="choice.letter"
              :aria-pressed="answers[question.q_no] === choice.letter"
              :class="{ used: section.questions.some((q) => answers[q.q_no] === choice.letter) }"
              @click="pickOption(choice.letter)"
            >
              {{ choice.label }}
            </button>
          </div>
          <p v-if="!disabled && section.type === 'paragraph_matching'" class="matching-help">
            点击原文段落字母，或在下方选择。
          </p>
          <template v-if="question.options">
            <label
              v-for="(text, letter) in question.options"
              :key="letter"
              class="option-row"
              :class="{ selected: answers[question.q_no] === letter }"
            >
              <input
                type="radio"
                :name="'r-' + question.q_no"
                :disabled="disabled"
                :checked="answers[question.q_no] === letter"
                @change="choose(question.q_no, String(letter))"
              />
              <b>{{ letter }}</b
              ><span>{{ text }}</span>
            </label>
          </template>
          <select
            v-else
            :value="answers[question.q_no] || ''"
            :disabled="disabled"
            class="answer-select"
            :aria-label="'第' + question.q_no + '题'"
            @change="choose(question.q_no, ($event.target as HTMLSelectElement).value)"
          >
            <option value="">{{ isCloze ? '选择单词' : '选择段落' }}</option>
            <option v-for="choice in choices" :key="choice.letter" :value="choice.letter">
              {{ choice.label }}
            </option>
          </select>
          <div v-if="!disabled" class="passage-nav">
            <button
              :disabled="question.q_no === section.questions[0]?.q_no"
              @click="pick(question.q_no - 1)"
            >
              上一题
            </button>
            <strong
              >已答 {{ section.questions.filter((q) => answers[q.q_no]).length }} /
              {{ section.questions.length }}</strong
            >
            <button
              :disabled="question.q_no === section.questions.at(-1)?.q_no"
              @click="pick(question.q_no + 1)"
            >
              下一题
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.question-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  padding: 15px 0;
  background: var(--cet-card-bg);
}
.question-nav button,
.cloze-blank {
  border: 1px solid var(--cet-card-border);
  border-radius: 8px;
  color: var(--cet-ink);
  background: var(--cet-body-bg);
  min-width: 44px;
  min-height: 38px;
  cursor: pointer;
}
.question-nav button.answered {
  color: var(--cet-brand);
}
.question-nav button span {
  font-size: 0.8em;
  margin-left: 4px;
}
.question-nav button[aria-pressed='true'],
.cloze-blank[aria-pressed='true'] {
  color: var(--cet-brand-fg);
  border-color: var(--cet-brand);
  background: var(--cet-brand);
}
.cloze-blank {
  padding: 1px 8px;
  min-height: 31px;
  font: 15px/1.4 var(--cet-font);
}
.passage-heading {
  margin: 24px 0 10px;
  font: 600 22px/1.5 var(--cet-serif);
}
.passage-nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: 24px;
}
.passage-nav button {
  padding: 10px 15px;
  background: var(--cet-card-bg);
  border: 1px solid var(--cet-card-border);
  border-radius: 8px;
  color: var(--cet-ink);
  cursor: pointer;
}
.passage-nav button:disabled {
  opacity: 0.45;
  cursor: default;
}
.passage-nav strong {
  font-size: 14px;
  font-weight: 500;
}
.reading-work {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(260px, 1fr);
  gap: 22px;
  align-items: start;
}
.source-pane,
.task-pane {
  min-width: 0;
  overflow-wrap: anywhere;
}
.reading-work .source-pane {
  max-height: max(370px, 65vh);
  overflow-y: auto;
  padding-right: 8px;
  scrollbar-gutter: stable;
}
.reading-work .source-pane:focus-visible {
  outline: 2px solid var(--cet-brand);
}
#app .reading-paper .source-pane .reading-passage {
  margin: 0 0 14px;
  padding: 18px;
  border: 0;
  border-radius: 10px;
}
#app .reading-paper .source-pane .reading-passage p {
  font-size: 19px;
  line-height: 1.8;
}
#app .reading-paper .task-pane .question-block {
  padding-top: 12px;
  border: 0;
}
#app .reading-paper .task-pane .question-block h3 {
  line-height: 1.55;
}
.reading-passage > .cloze-blank {
  margin-bottom: 8px;
}
.matching-help {
  margin: 0 0 10px;
  color: var(--cet-muted);
  font-size: 14px;
}
.answer-bank {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px;
  margin-bottom: 14px;
}
.answer-bank button {
  font-size: 15px;
  text-align: left;
  border-radius: 7px;
  border: 1px solid var(--cet-card-border);
  padding: 7px;
  color: var(--cet-ink);
  background: var(--cet-card-bg);
  cursor: pointer;
}
.answer-bank button.used {
  color: var(--cet-muted);
  background: var(--cet-body-bg);
}
.answer-bank button[aria-pressed='true'] {
  background: var(--cet-surface-2);
  border-color: var(--cet-brand);
  color: var(--cet-brand);
}
@media (max-width: 780px) {
  .reading-work {
    grid-template-columns: minmax(0, 1fr);
    gap: 0;
  }
  .reading-work .task-pane {
    grid-row: 1;
  }
  .reading-work .source-pane {
    max-height: 58vh;
  }
  .answer-bank {
    display: none;
  }
  #app .reading-paper .source-pane .reading-passage {
    padding: 12px;
  }
}
@media (min-width: 1051px) {
  .question-nav {
    position: sticky;
    top: var(--cet-nav-h);
    z-index: 2;
    border-bottom: 1px solid var(--cet-card-border);
  }
}
</style>
