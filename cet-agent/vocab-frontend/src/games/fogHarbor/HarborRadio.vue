<script setup lang="ts">
import { ref, onBeforeUnmount } from 'vue'
import { VideoPlay, VideoPause, RefreshRight, Reading } from '@element-plus/icons-vue'
import audioManager from '@/utils/audio'

defineProps<{ src: string }>()
const emit = defineEmits<{ heard: []; assist: [] }>()
const audio = ref<HTMLAudioElement>()
const playing = ref(false)
const error = ref(false)
const transcript = ref(false)
const elapsed = ref(0)
const duration = ref(0)
const bars = Array.from({ length: 40 }, (_, i) =>
  Math.round(8 + 14 * Math.abs(Math.sin(i * 2.1)) + 10 * Math.abs(Math.cos(i * 0.35)))
)
const format = (time: number) =>
  Math.floor(time / 60) + ':' + String(Math.floor(time % 60)).padStart(2, '0')

function pause() {
  audio.value?.pause()
}

function showText() {
  transcript.value = true
  emit('assist')
}

function failed() {
  error.value = true
  playing.value = false
  showText()
}

async function play(restart = false) {
  const el = audio.value
  if (!el) return
  if (!restart && !el.paused) {
    pause()
    return
  }
  audioManager.stopOnlineAudio()
  if (restart || el.ended) el.currentTime = 0
  try {
    await el.play()
    error.value = false
  } catch (e) {
    if (audio.value && (e as Error).name !== 'AbortError') failed()
  }
}

function progress() {
  const el = audio.value
  if (!el) return
  duration.value = Number.isFinite(el.duration) ? el.duration : 0
  elapsed.value = el.currentTime
}
function finish() {
  playing.value = false
  progress()
  emit('heard')
}
onBeforeUnmount(pause)
defineExpose({ pause })
</script>

<template>
  <div class="wharf-radio">
    <audio
      ref="audio"
      :src="src"
      preload="auto"
      @loadedmetadata="progress"
      @timeupdate="progress"
      @playing="playing = true"
      @pause="playing = false"
      @ended="finish"
      @error="failed"
    />
    <div class="wharf-reel">
      <button :aria-label="playing ? '暂停广播' : '播放广播'" @click="play()">
        <VideoPause v-if="playing" /><VideoPlay v-else />
      </button>
      <div class="wharf-freq" aria-hidden="true">
        <i
          v-for="(height, i) in bars"
          :key="i"
          :style="{ height: height + 'px' }"
          :class="{ heard: duration && elapsed / duration > i / bars.length }"
        />
      </div>
      <div class="wharf-time">{{ format(elapsed) }} / {{ format(duration) }}</div>
    </div>
    <div class="wharf-row">
      <button class="wharf-ghost" @click="play(true)"><RefreshRight />从头重听</button>
      <button
        class="wharf-ghost"
        :aria-expanded="transcript"
        @click="transcript ? (transcript = false) : showText()"
      >
        <Reading />{{ transcript ? '收起英文原文' : '查看英文原文' }}
      </button>
    </div>
    <div v-if="error" class="wharf-caption" role="status">广播暂时无法播放，可以阅读原文通关。</div>
    <slot v-if="transcript" />
  </div>
</template>
