<script setup lang="ts">
import { computed, ref } from 'vue'
import LearningModel from './LearningModel.vue'
import { masteryBooks, masteryRatio, type VocabularyMasteryStats } from './vocabularyMasteryMetrics'

const props = withDefaults(defineProps<{ stats: VocabularyMasteryStats | null; loading?: boolean; error?: boolean; motion?: boolean }>(), { motion: true })
const emit = defineEmits<{ retry: [] }>()
const selectedId = ref('vocabulary')
const books = computed(() => masteryBooks(props.stats))
const ratio = computed(() => masteryRatio(props.stats))
const selected = computed(() => books.value.find(book => book.id === selectedId.value) ?? books.value[0])
const count = (value: number | undefined) => value == null ? '—' : value.toLocaleString()
const percentage = computed(() => ratio.value == null ? '—' : new Intl.NumberFormat('zh-CN', { style: 'percent', maximumFractionDigits: 1 }).format(ratio.value))
const sourceUrl = computed(() => {
  try { const url = new URL(props.stats?.source.url ?? ''); return url.protocol === 'https:' || url.protocol === 'http:' ? url.href : undefined } catch { return undefined }
})
function select(id: string) { if (books.value.some(book => book.id === id && book.available)) selectedId.value = id }
</script>

<template>
  <section class="vocabulary-mastery" aria-labelledby="vocabulary-mastery-title" :aria-busy="loading">
    <div class="mastery-copy">
      <p class="mastery-eyebrow" v-if="stats?.book_progress">
        {{ stats.book === 'cet6' ? '六级' : '四级' }}词库已掌握 {{ count(stats.book_progress.mastered) }} / {{ count(stats.book_progress.total) }} 词
      </p>
      <p v-else class="mastery-eyebrow">词汇掌握进度</p>
      <h2 id="vocabulary-mastery-title">四六级大纲</h2>
      <p class="mastery-count"><span>已掌握</span><strong>{{ count(stats?.mastered) }}</strong><span>/ {{ count(stats?.total) }} 词目</span></p>
      <div v-if="ratio != null" class="mastery-meter" role="progressbar" aria-label="四六级大纲词目掌握进度" :aria-valuenow="stats!.mastered" :aria-valuemax="stats!.total" aria-valuemin="0" :aria-valuetext="`已掌握 ${stats!.mastered} / ${stats!.total} 词目`"><span :style="{ transform: `scaleX(${ratio})` }" /></div>
      <p v-if="loading" class="mastery-status" role="status">正在更新积累</p>
      <p v-else-if="error || !stats" class="mastery-status">暂时无法读取掌握记录 <button type="button" @click="emit('retry')">重试</button></p>
      <p v-else-if="stats.total === 0" class="mastery-status">词汇范围正在准备</p>
      <p v-else-if="ratio != null" class="mastery-status">已掌握 {{ percentage }}<span aria-hidden="true"> · </span><span>含四、六级共同词目</span></p>
      <details v-if="stats" class="mastery-source">
        <summary>数据来源</summary>
        <a class="art-link" v-if="sourceUrl" :href="sourceUrl" target="_blank" rel="noopener noreferrer">{{ stats.source.title }}</a>
        <span v-else>{{ stats.source.title }}</span>
        <p v-if="stats.mapped_entries != null">已映射 {{ count(stats.mapped_entries) }} / {{ count(stats.total) }} 词目</p>
      </details>
    </div>
    <div class="mastery-collection">
      <LearningModel class="mastery-model" model="vocabulary-shelf" alt="六册逐步点亮的词汇书，代表已掌握的大纲词目积累" interactive :active="motion" :selected-id="selectedId" :station-levels="books.map(book => book.level)" @select="select" />
      <div class="mastery-books" role="group" aria-label="选择词汇积累书册">
        <button v-for="book in books" :key="book.id" type="button" :disabled="!book.available" :aria-pressed="selectedId === book.id" :aria-label="`第 ${book.number} 册，点亮目标 ${book.target} 词目${book.level === 1 ? '，已点亮' : ''}`" :class="{ lit: book.level === 1 }" @click="select(book.id)"><span>{{ String(book.number).padStart(2, '0') }}</span><i :style="{ transform: `scaleX(${book.level})` }" aria-hidden="true" /></button>
      </div>
      <p class="mastery-milestone" aria-live="polite"><template v-if="selected.available"><span>第 {{ selected.number }} 册</span><strong>{{ selected.remaining === 0 ? '已点亮' : `再记住 ${count(selected.remaining ?? undefined)} 词目` }}</strong><small>点亮目标 {{ count(selected.target) }} 词目</small></template><template v-else>把每一点积累，放上自己的书架。</template></p>
    </div>
  </section>
</template>

<style scoped>
.vocabulary-mastery { display: grid; grid-template-columns: minmax(0, .9fr) minmax(0, 1.2fr); align-items: center; gap: 24px; padding: 28px 32px; border: 1px solid var(--cet-card-border); border-radius: 24px; color: var(--cet-ink); background: linear-gradient(150deg, var(--cet-card-bg), var(--cet-body-bg)); font: 16px/1.6 var(--cet-font); box-shadow: inset 0 1px 0 #fff, 0 18px 42px -32px #8ca5c8; }
.mastery-copy { min-width: 0; }
.mastery-eyebrow { margin: 0 0 12px; color: var(--cet-muted); font-size: 14px; }
.mastery-copy h2 { margin: 0; font-size: 26px; font-weight: 500; letter-spacing: -.02em; }
.mastery-count { display: flex; flex-wrap: wrap; gap: 5px 10px; align-items: baseline; margin: 18px 0; color: var(--cet-muted); }
.mastery-count > span:first-child { width: 100%; }
.mastery-count strong { font: 400 clamp(44px, 5vw, 64px)/1 var(--cet-serif); font-variant-numeric: tabular-nums; letter-spacing: -.04em; color: var(--cet-ink); }
.mastery-meter { height: 4px; border-radius: 4px; background: var(--cet-card-border); overflow: hidden; }
.mastery-meter span { display: block; width: 100%; height: 100%; background: var(--cet-brand); transform-origin: left; transition: transform 240ms ease; }
.mastery-status { margin: 14px 0 0; color: var(--cet-muted); }
.mastery-status button { min-height: 44px; padding: 4px 12px; border: 1px solid var(--cet-card-border); background: var(--cet-card-bg); color: var(--cet-brand); border-radius: 8px; font: inherit; cursor: pointer; }
.mastery-source { margin-top: 16px; color: var(--cet-muted); font-size: 14px; }
.mastery-source summary { width: fit-content; min-height: 44px; display: list-item; align-content: center; cursor: pointer; }
.mastery-source a { display: block; padding-block: 6px; color: var(--cet-brand); text-decoration-thickness: 1px; text-underline-offset: 3px; }
.mastery-source p { margin: 8px 0 0; }
.mastery-collection { min-width: 0; }
.mastery-model { height: 300px; }
.mastery-books { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 7px; }
.mastery-books button { position: relative; min-height: 44px; overflow: hidden; border: 1px solid var(--cet-card-border); border-radius: 8px 12px 12px 8px; background: var(--cet-card-bg); color: var(--cet-muted); font: 500 16px var(--cet-font); cursor: pointer; }
.mastery-books button i { position: absolute; bottom: 0; left: 0; width: 100%; height: 3px; background: var(--cet-brand); transform-origin: left; transition: transform 240ms ease; }
.mastery-books button[aria-pressed='true'] { border-color: var(--cet-brand); color: var(--cet-brand); background: var(--cet-surface-2); }
.mastery-books button.lit { color: var(--cet-brand); }
.mastery-books button:disabled { opacity: .4; cursor: default; }
.mastery-milestone { display: flex; flex-wrap: wrap; justify-content: center; gap: 3px 12px; min-height: 48px; margin: 14px 0 0; color: var(--cet-muted); }
.mastery-milestone strong { font-weight: 500; color: var(--cet-brand); }
.mastery-milestone small { flex-basis: 100%; text-align: center; font-size: 14px; }
.vocabulary-mastery :is(button, a, summary):focus-visible { outline: 2px solid var(--cet-brand); outline-offset: 3px; }
@media (hover: hover) { .mastery-books button:not(:disabled):hover { background: var(--cet-surface-2); } }
@media (max-width: 640px) { .vocabulary-mastery { grid-template-columns: minmax(0, 1fr); padding: 24px 20px; gap: 8px; } .mastery-model { height: 270px; } .mastery-count > span:first-child { width: auto; } .mastery-count strong { font-size: 44px; } }
@media (prefers-reduced-motion: reduce) { .mastery-meter span, .mastery-books button i { transition: none; } }
</style>
