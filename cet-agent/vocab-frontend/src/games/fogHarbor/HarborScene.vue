<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Location } from '@element-plus/icons-vue'
import { drawHarbor, type Scene } from './art'

const props = defineProps<{ scene: Scene }>()
const places: Record<Scene, string> = {
  dock: '码头 · 登船口',
  depot: '码头 · 寄存处',
  cafe: '港湾咖啡店',
  tower: '西街 · 钟楼',
  archive: '钟楼 · 档案室',
  locker: '档案室 · 储物柜',
  shuttle: '雾岛 · 接驳站',
  boat: '码头 · 候船区',
  radio: '港口 · 广播室',
  sea: '渡轮 · 雾港海峡',
  stage: '音乐节 · 控制台',
  show: '音乐节 · 主舞台'
}
const canvas = ref<HTMLCanvasElement>()
let resize: ResizeObserver | undefined
let frame = 0
function draw(amount = 1) {
  if (canvas.value) drawHarbor(canvas.value, props.scene, amount)
}
function paint() {
  cancelAnimationFrame(frame)
  frame = 0
  if (
    !['sea', 'show'].includes(props.scene) ||
    window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  ) {
    draw()
    return
  }
  const start = performance.now()
  function tick(now: number) {
    const t = Math.min(1, Math.max(0, (now - start) / 1100))
    draw(1 - (1 - t) ** 3)
    frame = t < 1 ? requestAnimationFrame(tick) : 0
  }
  tick(start)
}
onMounted(() => {
  draw()
  if (typeof ResizeObserver !== 'undefined') {
    resize = new ResizeObserver(() => {
      if (!frame) draw()
    })
    resize.observe(canvas.value!)
  }
})
watch(() => props.scene, paint, { flush: 'post' })
onBeforeUnmount(() => {
  cancelAnimationFrame(frame)
  resize?.disconnect()
})
</script>
<template>
  <div class="wharf-visual">
    <canvas ref="canvas" id="fog-view" aria-hidden="true" />
    <span class="wharf-stamp"><Location />{{ places[scene] }}</span>
  </div>
</template>
