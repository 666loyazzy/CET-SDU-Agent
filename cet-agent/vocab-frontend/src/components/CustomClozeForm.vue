<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Book } from '@/composables/vocabSession'
import type { ClozeSentence } from '@/content/sentenceBank'
import { makeCustomSentence, sentenceKey, sentenceTokens } from '@/utils/sentenceCloze'

const props = defineProps<{ book: Book; knownKeys: ReadonlySet<string> }>()
const emit = defineEmits<{ add: [entry: ClozeSentence]; cancel: [] }>()
const sentence = ref('')
const chinese = ref('')
const selected = ref<number | null>(null)
const tokens = computed(() => sentenceTokens(sentence.value))
const entry = computed(() => selected.value === null ? undefined : makeCustomSentence(sentence.value, selected.value, props.book, chinese.value))
const duplicate = computed(() => Boolean(entry.value && props.knownKeys.has(sentenceKey(entry.value))))

function submit() {
  if (entry.value && !duplicate.value) emit('add', entry.value)
}
</script>

<template>
  <form class="custom-cloze" @submit.prevent="submit">
    <label for="custom-sentence">英文原句</label>
    <textarea id="custom-sentence" v-model="sentence" rows="2" lang="en" maxlength="600" required @input="selected = null" />
    <template v-if="tokens.length >= 3">
      <p id="cloze-pick-word">点选句中要挖掉的词</p>
      <div class="cloze-tokens" lang="en" role="group" aria-labelledby="cloze-pick-word">
        <template v-for="(token, index) in tokens" :key="token.start">
          <span>{{ sentence.slice(tokens[index - 1]?.end ?? 0, token.start) }}</span>
          <button v-if="index > 0 && index < tokens.length - 1" type="button"
            :aria-pressed="selected === token.start" @click="selected = token.start">{{ token.word }}</button>
          <span v-else>{{ token.word }}</span>
        </template><span>{{ sentence.slice(tokens[tokens.length - 1].end) }}</span>
      </div>
    </template>
    <p v-else-if="sentence.trim()" role="status">至少需要三个英文单词，让空格前后都有语境。</p>
    <label for="custom-translation">中文句意（选填）</label>
    <input id="custom-translation" v-model="chinese" type="text" maxlength="300" />
    <p v-if="duplicate" role="status">这句话的这个填空已经在题库里了。</p>
    <div class="phrase-actions">
      <button type="submit" class="phrase-btn primary" :disabled="!entry || duplicate">加入并练习</button>
      <button type="button" class="phrase-btn secondary" @click="emit('cancel')">取消</button>
    </div>
  </form>
</template>

<style scoped>
.custom-cloze { display: grid; gap: 8px; padding: 18px 0; border-bottom: 1px solid var(--cet-line); }
.custom-cloze label, .custom-cloze p { margin: 0; color: var(--cet-text); font: 500 15px/1.55 var(--cet-font); }
.custom-cloze :is(textarea, input) {
  box-sizing: border-box;
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--cet-input-border);
  border-radius: 9px;
  background: var(--cet-input-bg);
  color: var(--cet-ink);
  font: inherit;
}
.custom-cloze textarea { resize: vertical; }
.cloze-tokens { padding: 4px 0 8px; color: var(--cet-muted); font: 500 21px/1.9 var(--cet-serif); overflow-wrap: anywhere; white-space: pre-wrap; }
.cloze-tokens button { padding: 0 .16em; border: 0; border-bottom: 2px solid var(--cet-input-border); background: transparent; color: var(--cet-ink); font: inherit; cursor: pointer; }
.cloze-tokens button:is([aria-pressed='true'], :hover) { border-color: var(--cet-brand); background: var(--cet-brand-tint); color: var(--cet-brand-deep); }
.custom-cloze .phrase-actions { justify-content: flex-start; margin-top: 4px; }
</style>
