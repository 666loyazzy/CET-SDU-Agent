<script setup lang="ts">
import { RouterView } from 'vue-router'
import LearningTaskBar from './components/LearningTaskBar.vue'
import { onMounted, onBeforeUnmount } from 'vue'
import { refreshTeaching, syncTeaching } from './composables/teaching'

function onFocus() {
  if (!document.hidden && !location.hash.startsWith('#/skills')) void refreshTeaching()
}
onMounted(() => {
  if (!location.hash.startsWith('#/skills')) void refreshTeaching()
  window.addEventListener('cet-teaching-changed', syncTeaching)
  window.addEventListener('focus', onFocus)
  document.addEventListener('visibilitychange', onFocus)
})
onBeforeUnmount(() => {
  window.removeEventListener('cet-teaching-changed', syncTeaching)
  window.removeEventListener('focus', onFocus)
  document.removeEventListener('visibilitychange', onFocus)
})
</script>

<template>
  <RouterView />
  <LearningTaskBar />
</template>
