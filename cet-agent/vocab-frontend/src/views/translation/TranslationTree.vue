<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import type { Book } from '@/composables/vocabSession'
import { mountTree } from './tree.js'
import styles from './tree.css?inline'

const props = defineProps<{ book: Book; source: string; examDraft?: { answer: string; at: number } }>()
const emit = defineEmits<{ settings: [] }>()
const host = ref<HTMLElement>()
let dispose: (() => void) | undefined

onMounted(() => {
  if (!host.value) return
  // Isolate the instrument's local styles, IDs and delegated controls.
  const root = host.value.attachShadow({ mode: 'open' })
  const css = document.createElement('style')
  css.textContent = styles
  root.append(css)
  dispose = mountTree(root, props.book, props.source, () => emit('settings'), props.examDraft)
})
onBeforeUnmount(() => dispose?.())
</script>

<template>
  <section ref="host" class="tr-instrument" aria-label="全文思维树"></section>
</template>
