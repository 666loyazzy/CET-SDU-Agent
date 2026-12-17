<script setup lang="ts">
import { ref } from 'vue'
import TopNav from '@/components/TopNav.vue'
import { currentLevel } from '@/composables/vocabSession'
import ReadingWorkspace from './ReadingWorkspace.vue'

const level = ref(currentLevel())
</script>

<template>
  <TopNav active="reading" @level-change="level = $event" />
  <KeepAlive :max="2">
    <ReadingWorkspace :key="level" :level="level" />
  </KeepAlive>
</template>
