<script setup lang="ts">
import { ref } from 'vue'
import TopNav from '@/components/TopNav.vue'
import { currentLevel } from '@/composables/vocabSession'
import ListeningWorkspace from './ListeningWorkspace.vue'

const level = ref(currentLevel())
</script>

<template>
  <TopNav active="listening" @level-change="level = $event" />
  <KeepAlive :max="2">
    <ListeningWorkspace :key="level" :level="level" />
  </KeepAlive>
</template>
