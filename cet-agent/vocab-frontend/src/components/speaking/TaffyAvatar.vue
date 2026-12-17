<script setup lang="ts">
import { ref } from 'vue'
import { TaffyMotion } from './taffyMotion'
import { usePartnerStage } from './usePartnerStage'

const emit = defineEmits<{ ready: []; failed: [message: string] }>()
const canvas = ref<HTMLCanvasElement>()
const { ready, error, greet, controls } = usePartnerStage('塔菲', new TaffyMotion(), canvas, async () => {
  async function loadImage(name: string) {
    const image = new Image()
    image.src = import.meta.env.BASE_URL + 'models/taffy/' + name + '.png'
    await image.decode()
    return image
  }
  const [{ createTaffyRig }, head, skirt, hand] = await Promise.all([
    import('./taffyRig'), loadImage('portrait'), loadImage('skirt'), loadImage('hand')
  ])
  return element => createTaffyRig(element, head, skirt, hand)
}, emit)
defineExpose(controls)
</script>

<template>
  <div class="taffy-avatar">
    <canvas ref="canvas" aria-hidden="true" />
    <button v-if="ready" class="greet" type="button" aria-label="跟塔菲打招呼" title="跟塔菲打招呼" @click="greet" />
    <span v-else role="status">{{ error || '正在加载塔菲…' }}</span>
  </div>
</template>

<style scoped>
.taffy-avatar {
  position: absolute; inset: 0; display: grid; place-items: center;
  color: #744556; font-weight: 500; container-type: size;
}
/* Limit the zoom on tall screens so the full width of the skirt still fits. */
canvas, .greet { position: absolute; --frame-height: min(100cqh, 205cqw); }
canvas { bottom: 0; width: min(100%, 65cqh); height: var(--frame-height); }
.greet {
  width: calc(var(--frame-height) * .32); height: calc(var(--frame-height) * .3);
  bottom: calc(var(--frame-height) * .68);
  border: none; border-radius: 50%; background: transparent; cursor: pointer;
}
span { padding: 10px 16px; background: #ffffffeb; border-radius: 14px; }
</style>
