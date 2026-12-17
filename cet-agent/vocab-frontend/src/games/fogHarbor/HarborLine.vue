<script setup lang="ts">
import { computed, ref, onMounted, watch } from 'vue'
import { Document } from '@element-plus/icons-vue'
import { definitions, isHarborWord, type HarborWord } from './content'
import { drawPortrait } from './art'

const props = defineProps<{ text: string; speaker?: string; staff?: boolean; document?: boolean }>()
const emit = defineEmits<{ lookup: [word: HarborWord, example: string] }>()
const face = ref<HTMLCanvasElement>()
const opened = ref<HarborWord>()
const tokens = computed(() =>
  props.text.split(/([a-z]+)/i).map((text) => {
    const word = text.toLowerCase()
    return { text, word: isHarborWord(word) ? word : null }
  })
)
function lookup(word: HarborWord) {
  opened.value = opened.value === word ? undefined : word
  if (opened.value) emit('lookup', word, props.text)
}
function portrait() {
  if (face.value) drawPortrait(face.value, !!props.staff)
}
onMounted(portrait)
watch(
  () => props.text,
  () => {
    opened.value = undefined
    portrait()
  },
  { flush: 'post' }
)
</script>
<template>
  <div :class="{ 'wharf-talk': speaker }">
    <span v-if="speaker && document" class="wharf-face wharf-paper"><Document /></span>
    <canvas
      v-else-if="speaker"
      class="wharf-face"
      ref="face"
      width="24"
      height="24"
      aria-hidden="true"
    />
    <div>
      <div v-if="speaker" class="wharf-speaker">{{ speaker }}</div>
      <div class="wharf-english" lang="en">
        <template v-for="(part, i) in tokens" :key="i"
          ><button
            v-if="part.word"
            class="wharf-word"
            :aria-expanded="opened === part.word"
            @click="lookup(part.word)"
          >
            {{ part.text }}</button
          ><template v-else>{{ part.text }}</template></template
        >
      </div>
    </div>
  </div>
  <div v-if="opened" class="wharf-meaning" role="status">
    <b lang="en">{{ opened }}</b
    >{{ definitions[opened] }}
    <slot :word="opened" />
  </div>
</template>
