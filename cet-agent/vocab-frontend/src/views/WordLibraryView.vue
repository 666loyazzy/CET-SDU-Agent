<script setup lang="ts">
import { ref } from 'vue'
import TopNav from '@/components/TopNav.vue'
import { currentLevel } from '@/composables/vocabSession'
import WordLibraryWorkspace from './WordLibraryWorkspace.vue'

const level = ref(currentLevel())
</script>

<template>
  <TopNav active="vocab" @level-change="level = $event" />
  <KeepAlive :max="2">
    <WordLibraryWorkspace :key="level" :level="level" />
  </KeepAlive>
</template>
