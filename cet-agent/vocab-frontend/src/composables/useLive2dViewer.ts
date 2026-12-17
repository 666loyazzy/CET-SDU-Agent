import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue'
import { Viewer } from '@/live2d/viewer'
import type { LocalModel } from '@/live2d/localModel'

// Vue 生命周期外壳: canvas 挂上后创 Viewer.setup(), 组件卸载时 dispose
export function useLive2dViewer(canvasRef: Ref<HTMLCanvasElement | null>, modelUrl: string | LocalModel) {
  const viewer = new Viewer()
  const loading = ref(true)
  const error = ref<string | null>(null)
  let disposed = false

  onMounted(async () => {
    if (!canvasRef.value) {
      error.value = 'canvas 未挂载'
      loading.value = false
      return
    }
    try {
      await viewer.setup(canvasRef.value, modelUrl)
      if (disposed) return
      loading.value = false
    } catch (e: any) {
      viewer.dispose()
      if (disposed) return
      error.value = e?.message ?? String(e)
      loading.value = false
      console.error('Live2D 加载失败:', e)
    }
  })

  onBeforeUnmount(() => {
    disposed = true
    viewer.dispose()
  })

  return { viewer, loading, error }
}
