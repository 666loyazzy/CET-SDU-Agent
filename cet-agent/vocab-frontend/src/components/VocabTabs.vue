<script setup lang="ts">
defineProps<{ active: 'typing' | 'dictation' | 'wordbook' | 'phrases' | 'cloze' | 'synonyms' }>()
const appBase = import.meta.env.BASE_URL
</script>

<template>
  <nav class="vocab-tabs" role="tablist">
    <a
      :href="`${appBase}#/typing`"
      class="vocab-tab"
      role="tab"
      :aria-selected="active === 'typing'"
      :class="{ active: active === 'typing' }"
    >打字</a>
    <a
      :href="`${appBase}#/dictation`"
      class="vocab-tab"
      role="tab"
      :aria-selected="active === 'dictation'"
      :class="{ active: active === 'dictation' }"
    >默写</a>
    <a
      :href="`${appBase}#/wordbook`"
      class="vocab-tab"
      role="tab"
      :aria-selected="active === 'wordbook'"
      :class="{ active: active === 'wordbook' }"
    >背单词</a>
    <a
      :href="`${appBase}#/phrases`"
      class="vocab-tab"
      role="tab"
      :aria-selected="active === 'phrases'"
      :class="{ active: active === 'phrases' }"
    >短语句式</a>
    <a
      :href="`${appBase}#/cloze`"
      class="vocab-tab"
      role="tab"
      :aria-selected="active === 'cloze'"
      :class="{ active: active === 'cloze' }"
    >句子填空</a>
    <a :href="`${appBase}#/synonyms`" class="vocab-tab" role="tab" :aria-selected="active === 'synonyms'" :class="{ active: active === 'synonyms' }">同义星系</a>
  </nav>
</template>

<style scoped>
.vocab-tabs {
  display: flex;
  overflow-x: auto;
  flex-wrap: wrap;
  gap: 4px;
  padding: 10px 20px 0;
  border-bottom: 1px solid var(--cet-card-border, #2a2a2a);
  background: var(--cet-body-bg, #1a1a1a);
}
.vocab-tab {
  padding: 10px 18px;
  font-size: 14px;
  font-weight: 600;
  color: var(--cet-muted, #888);
  text-decoration: none;
  white-space: nowrap;
  border-bottom: 2px solid transparent;
  transition: color 160ms ease, border-color 160ms ease;
}
.vocab-tab:hover { color: var(--cet-ink, #fff); }
.vocab-tab.active {
  color: var(--cet-brand, #4d9fff);
  border-bottom-color: var(--cet-brand, #4d9fff);
}
@media(max-width: 510px) {
  .vocab-tabs { padding-inline: 6px; gap: 0 }
  .vocab-tab { padding-inline: 9px }
}
</style>
