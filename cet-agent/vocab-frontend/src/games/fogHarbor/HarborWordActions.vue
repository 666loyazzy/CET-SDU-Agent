<script setup lang="ts">
import { ref } from 'vue'
import { Headset, CollectionTag, Check } from '@element-plus/icons-vue'
import { saveSharedWord } from '@/api/savedWords'
import type { Book } from '@/composables/vocabSession'
import { definitions, isHarborWord } from './content'

const props = defineProps<{
  book: Book
  note: { word: string; example: string; meaning?: string }
  saved: boolean
}>()
const emit = defineEmits<{ saved: []; speak: [] }>()
const busy = ref(false)
const error = ref('')

async function save() {
  if (busy.value || props.saved) return
  busy.value = true
  error.value = ''
  try {
    await saveSharedWord({
      level: props.book,
      word: props.note.word,
      meaning:
        props.note.meaning ??
        (isHarborWord(props.note.word) ? definitions[props.note.word] : props.note.word),
      example: props.note.example,
      source_module: 'manual',
      source_type: 'manual',
      source_id: 0
    })
    emit('saved')
  } catch (e) {
    error.value = e instanceof Error ? e.message : '加入失败，请稍后重试'
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <div class="wharf-buttons">
    <button class="wharf-ghost" @click="emit('speak')"><Headset />发音</button>
    <button class="wharf-ghost" :disabled="busy || saved" @click="save">
      <Check v-if="saved" /><CollectionTag v-else />{{
        saved ? '已加入生词本' : busy ? '正在加入…' : '加入生词本'
      }}
    </button>
    <span v-if="error" role="status">{{ error }}</span>
  </div>
</template>
