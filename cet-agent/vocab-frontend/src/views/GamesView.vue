<script setup lang="ts">
import { ref, computed } from 'vue'
import { Back } from '@element-plus/icons-vue'
import TopNav from '@/components/TopNav.vue'
import { bookFromLevel, currentBook } from '@/composables/vocabSession'
import HarborEpisode from '@/games/fogHarbor/HarborEpisode.vue'
import GameGallery from '@/games/collection/GameGallery.vue'
import AdventurePlay from '@/games/collection/AdventurePlay.vue'
import { lookupGame } from '@/games/collection/catalog'
import '@/games/collection/atlas.css'

const props = defineProps<{ gameId?: string }>()
const book = ref(currentBook())
const selected = computed(() => lookupGame(props.gameId ?? ''))
</script>
<template>
  <TopNav active="games" @level-change="book = bookFromLevel($event)" />
  <div v-if="gameId === 'harbor'" :key="'harbor-' + book">
    <div class="atlas-return">
      <a href="#/games"><Back />游戏大厅</a>
    </div>
    <HarborEpisode :book="book" />
  </div>
  <AdventurePlay v-else-if="selected" :key="selected.id + book" :book="book" :game="selected" />
  <GameGallery v-else :key="book" :book="book" />
</template>
