<script setup lang="ts">
import { ref, watch } from 'vue'
import { useLive2dViewer } from '@/composables/useLive2dViewer'
import type { ExpressionIntent } from '@/live2d/expressions'
import type { LocalModel } from '@/live2d/localModel'

const props = defineProps<{
  modelUrl: string | LocalModel
}>()
const emit = defineEmits<{ ready: []; failed: [message: string] }>()

const canvasRef = ref<HTMLCanvasElement | null>(null)
const { viewer, loading, error } = useLive2dViewer(canvasRef, props.modelUrl)
watch(loading, pending => {
  if (pending) return
  if (error.value) emit('failed', error.value)
  else emit('ready')
})

defineExpose({
  stopSpeech: () => viewer.stopSpeech(),
  speak: (buffer: ArrayBuffer, onEnded?: () => void) => viewer.speak(buffer, onEnded),
  connectMic: (stream: MediaStream) => viewer.connectMic(stream),
  setExpression: (nameOrIndex: string | number | undefined) => viewer.setExpression(nameOrIndex),
  clearExpression: () => viewer.clearExpression(),
  applyExpressionIntent: (intent: ExpressionIntent) => viewer.applyExpressionIntent(intent),
  simulateTurn: (intent?: ExpressionIntent, opts?: { thinkMs?: number; speakMs?: number }) =>
    viewer.simulateTurn(intent, opts),
  setState: (state: 'idle' | 'listening' | 'thinking' | 'speaking') => viewer.setState(state),
  getState: () => viewer.getState(),
  triggerAttention: () => viewer.triggerAttention(),
  noteActivity: () => viewer.noteActivity(),
  listExpressions: () => viewer.listExpressions(),
  listMotions: () => viewer.listMotions(),
  playMotion: (group: string, index?: number) => viewer.playMotion(group, index),
  isReady: () => viewer.isReady,
})
</script>

<template>
  <div class="live2d-stage">
    <canvas ref="canvasRef" class="live2d-canvas" />
    <div v-if="loading" class="overlay">正在加载角色…</div>
    <div v-if="error" class="overlay error">加载失败: {{ error }}</div>
  </div>
</template>

<style scoped>
.live2d-stage {
  position: relative;
  width: 100%;
  height: 100%;
}
.live2d-canvas {
  width: 100%;
  height: 100%;
  display: block;
}
.overlay {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  pointer-events: none;
  color: #aaa;
  font-size: 14px;
}
.overlay.error {
  color: #e57373;
}
</style>
