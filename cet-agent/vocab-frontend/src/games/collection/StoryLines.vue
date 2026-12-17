<script setup lang="ts">
import { computed } from 'vue'
const props = defineProps<{ lines: string[]; words: Record<string, string>; active?: string }>()
const emit = defineEmits<{ lookup: [word: string, example: string] }>()
const rows = computed(() =>
  props.lines.map((line) =>
    line
      .split(/([A-Za-z]+)/)
      .filter(Boolean)
      .map((text) => {
        const word = text.toLowerCase()
        return { text, word: Object.prototype.hasOwnProperty.call(props.words, word) ? word : '' }
      })
  )
)
</script>
<template>
  <div class="atlas-lines" lang="en" aria-live="polite">
    <p v-for="(parts, n) in rows" :key="n" class="wharf-english">
      <template v-for="(piece, k) in parts" :key="k">
        <button
          v-if="piece.word"
          class="wharf-word"
          :aria-expanded="piece.word === active"
          @click="emit('lookup', piece.word, lines[n])"
        >
          {{ piece.text }}
        </button>
        <template v-else>{{ piece.text }}</template>
      </template>
    </p>
  </div>
</template>
