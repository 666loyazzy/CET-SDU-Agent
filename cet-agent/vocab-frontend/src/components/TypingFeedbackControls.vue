<script setup lang="ts">
defineProps<{ effectsEnabled: boolean; reducedMotion: boolean; soundEnabled: boolean }>()
const emit = defineEmits<{ 'toggle-motion': []; 'toggle-sound': [] }>()
</script>

<template>
  <div class="feedback-controls">
    <button
      type="button"
      class="feedback-toggle motion-toggle"
      :aria-pressed="effectsEnabled"
      :title="reducedMotion ? '系统已开启减少动态效果' : '切换打字动效'"
      @click="emit('toggle-motion')"
    >
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
        <path d="m12 3 2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5L12 3Z" stroke-linejoin="round" />
      </svg>
      {{ !effectsEnabled ? '动效已关' : reducedMotion ? '动效已减弱' : '打字动效' }}
    </button>
    <button
      type="button"
      class="feedback-toggle sound-toggle"
      aria-label="打字音效"
      :aria-pressed="soundEnabled"
      title="切换正确、错误和完成提示音"
      @click="emit('toggle-sound')"
    >
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
        <path d="M11 5 6 9H3v6h3l5 4V5Z" stroke-linejoin="round" />
        <path v-if="soundEnabled" d="M15 8a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14" stroke-linecap="round" />
        <path v-else d="m15 9 6 6m0-6-6 6" stroke-linecap="round" />
      </svg>
      {{ soundEnabled ? '音效已开' : '音效已关' }}
    </button>
  </div>
</template>

<style scoped>
.feedback-controls { display: flex; flex-wrap: wrap; gap: 8px; }
.feedback-toggle {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 44px;
  padding: 8px 12px;
  border: 1px solid var(--cet-card-border);
  border-radius: 12px;
  background: var(--cet-card-bg);
  color: var(--cet-muted);
  font: inherit;
  white-space: nowrap;
  cursor: pointer;
  transition: transform 160ms ease;
}
.feedback-toggle svg { width: 19px; height: 19px; }
.feedback-toggle[aria-pressed='true'] { background: var(--cet-brand-tint); color: var(--cet-brand); }
.feedback-toggle:hover { border-color: var(--cet-brand); }
.feedback-toggle:active { transform: translateY(1px); }
.feedback-toggle:focus-visible { outline: 2px solid var(--cet-brand); outline-offset: 3px; }
@media (max-width: 700px) { .feedback-toggle { padding-inline: 8px; } }
@media (prefers-reduced-motion: reduce) { .feedback-toggle { transition: none; } }
</style>
