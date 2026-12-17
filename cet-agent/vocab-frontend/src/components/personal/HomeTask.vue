<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { Level } from '@/api/personal'
import { modules, taskTypes, useOverview, useTask } from './overview'

const props = defineProps<{ level: Level }>()
const emit = defineEmits<{ (event:'budget', minutes?:number):void }>()
const {data, error, busy, reload} = useOverview(props.level)
const pick = ref(0)
const expanded = ref(false)
const tasks = computed(() => {
  const d = data.value
  if (!d) return []
  return (d.recommendation ? [d.recommendation, ...d.alternatives] : d.alternatives)
    .filter(t => t.minutes <= d.minutes)
})
watch(data, d => {
  pick.value = 0
  emit('budget',d?.settings.settings.daily_minutes)
})
const next = computed(() => tasks.value[pick.value])
const {pending,launch,launchError} = useTask(props.level,()=>next.value,()=>!!data.value?.settings.settings.tracking)
</script>

<template>
  <section v-if="data && next" class="home-task" aria-label="今日建议">
    <div class="ht-overview">
      <RouterLink to="/progress">今日建议 ↗</RouterLink>
      <span class="ht-budget">可用 {{ data.minutes }} 分钟</span>
    </div>
    <div class="ht-focus">
      <div class="ht-line">
        <span>{{ taskTypes[next.kind] }} · {{ modules[next.module] || '练习' }}</span>
        <span class="ht-time">{{ next.minutes }} MIN</span>
      </div>
      <strong>{{ next.title }}</strong>
      <div class="ht-reason">{{ next.reason }}</div>
    </div>
    <div class="ht-controls">
      <button v-if="tasks.length>1" class="ht-alt" type="button" :disabled="pending" @click="pick=(pick+1)%tasks.length">换一项</button>
      <button type="button" :disabled="pending" @click="launch">{{ pending ? '打开中…' : '开始练习 →' }}</button>
    </div>
    <div class="ht-footer">
      <button type="button" class="ht-alt" :aria-expanded="expanded" @click="expanded=!expanded">{{ expanded ? '收起安排 −' : '今日安排 ＋' }}</button>
      <span v-if="data.summary.due_words">{{ data.summary.due_words }} 个词待复习</span>
      <span v-if="data.settings.settings.personalized && data.summary.retests_due">{{ data.summary.retests_due }} 项待复测</span>
      <RouterLink to="/progress?tab=profile">查看画像 ↗</RouterLink>
    </div>
    <div v-if="expanded" class="ht-plan">
      <strong>建议顺序 · {{ data.minutes }} 分钟内</strong>
      <ol><li v-for="(line,i) in (next.plan || data.plan)" :key="i">{{ line }}</li></ol>
      <RouterLink to="/progress">调整今天的时间和设备条件 →</RouterLink>
    </div>
    <p v-if="launchError" role="alert">{{ launchError }} <button type="button" @click="reload">刷新建议</button></p>
  </section>
  <section v-else-if="!busy && (data || error)" class="home-task" aria-label="今日建议">
    <span>{{ error ? '今日建议暂时不可用。' : '今天暂无合适任务，可以调整可用时间或自由练习。' }}</span>
    <button v-if="error" type="button" @click="reload">重试</button>
    <RouterLink to="/progress">查看进度 ↗</RouterLink>
  </section>
</template>
