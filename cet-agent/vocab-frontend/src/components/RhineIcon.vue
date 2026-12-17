<script setup lang="ts">
const paths = {
  settings: 'M10.4 2h3.2l.5 2.4 1.8.8 2.1-1.4 2.2 2.2-1.4 2.1.8 1.8 2.4.5v3.2l-2.4.5-.8 1.8 1.4 2.1-2.2 2.2-2.1-1.4-1.8.8-.5 2.4h-3.2l-.5-2.4-1.8-.8L6 20.2 3.8 18l1.4-2.1-.8-1.8-2.4-.5v-3.2l2.4-.5.8-1.8L3.8 6 6 3.8l2.1 1.4 1.8-.8zM15.3 12a3.3 3.3 0 1 1-6.6 0 3.3 3.3 0 1 1 6.6 0z',
  mail: 'M3 5h18v14H3zM3 6l9 7 9-7M3 19l6-6m12 6-6-6',
  calendar: 'M3 5h18v16H3zM7 2v6m10-6v6M3 10h18M6 14h3m2 0h3m2 0h2M6 17h3m2 0h3',
  blocks: 'M3 7l9-5 9 5-9 5zM3 7v10l9 5 9-5V7M12 12v10M3 12l9 5 9-5M7.5 4.5l9 5v5',
  library: 'M3 4h4v16H3zM7 4h5v16H7zM13 5l4-1 4 15-4 1zM3 8h9M3 17h9',
  page: 'M4 2h11l5 5v15H4zM15 2v6h5M8 8h4m-4 5h8m-8 4h8',
  checked: 'M4 2h11l5 5v15H4zM15 2v6h5M8 14l3 3 6-6'
}
defineProps<{ name: keyof typeof paths }>()
</script>
<template>
  <svg class="rhine-icon" width="22" height="22" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5" fill="none" aria-hidden="true">
    <path :d="paths[name]" />
  </svg>
</template>
