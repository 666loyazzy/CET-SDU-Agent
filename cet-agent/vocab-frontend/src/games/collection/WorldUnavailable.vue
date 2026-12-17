<script setup lang="ts">
defineOptions({ inheritAttrs: false })
function reload() {
  window.location.reload()
}
</script>
<template>
  <div class="wharf-response wharf-warn" role="alert">
    <span>场景资源加载失败，重新加载后可以从当前关继续。</span>
    <button class="wharf-primary" @click="reload">重新加载</button>
  </div>
</template>
