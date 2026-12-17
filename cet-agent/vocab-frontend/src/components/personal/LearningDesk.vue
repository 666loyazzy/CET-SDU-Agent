<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import type { Level } from '@/api/personal'
import { levelName, useOverview } from './overview'
import LearningToday from './LearningToday.vue'
import LearningProfile from './LearningProfile.vue'
import LearningHistory from './LearningHistory.vue'
import LearningSettings from './LearningSettings.vue'
import './desk.css'

const props = defineProps<{ level:Level }>()
const emit = defineEmits<{(e:'fallback'):void; (e:'refresh'):void}>()
const {data,options,days,busy,error,change,reload,refreshKey} = useOverview(props.level)
const tabs = { today:'今日建议', profile:'能力画像', history:'学习轨迹', settings:'目标与记忆' }
const tab = ref<keyof typeof tabs>('today')
const route = useRoute()
const selected = ref<string>()
const notice = ref('')
const mast = ref<HTMLElement>()
const budget = computed(() => options.value.minutes ?? data.value?.minutes)
const choices = computed(() => Array.from(new Set([5,15,30,data.value?.settings.settings.daily_minutes || 30])).sort((a,b)=>a-b))
watch(error, message => { if (message) emit('fallback') })
watch([() => route?.query?.tab, () => route?.query?.metric], ([value,metric]) => {
  if (typeof value === 'string' && Object.prototype.hasOwnProperty.call(tabs, value)) {
    open(value as keyof typeof tabs,typeof metric==='string' ? metric : undefined)
  } else open('today')
}, { immediate:true })
function open(next:keyof typeof tabs, metric?:string){
  tab.value = next
  selected.value = metric
  notice.value = ''
  if (next==='today') days.value = 30
  if (mast.value && mast.value.getBoundingClientRect().top < 0) mast.value.scrollIntoView({block:'start'})
}
function refresh(message='', resetMinutes=false){
  notice.value = message
  if (resetMinutes) change({...options.value,minutes:undefined})
  reload()
  emit('refresh')
}
function changeBudget(minutes:number){
  notice.value = ''
  change({ ...options.value, minutes })
}
</script>

<template>
  <div class="lr-desk" ref="mast">
    <header class="lr-row lr-mast">
      <div>
        <h1>学习进度</h1>
        <p>{{ levelName(level) }}<span v-if="data">　/　{{ data.study_day }}</span></p>
      </div>
      <div class="lr-tools" :class="{ 'lr-budget':tab==='today' }">
        <template v-if="tab==='today'">
          <span>今天可用</span>
          <div class="lr-group" role="group" aria-label="今天可用时间">
            <button v-for="n in choices" :key="n" :aria-pressed="budget===n" @click="changeBudget(n)">{{ n }} 分钟</button>
          </div>
          <label class="lr-check"><input type="checkbox" :checked="!options.audio" @change="change({...options,audio:!options.audio,mic:false})">静音学习</label>
          <label v-if="options.audio" class="lr-check"><input type="checkbox" :checked="options.mic" @change="change({...options,mic:!options.mic})">可录音</label>
        </template>
        <template v-else-if="tab==='profile'">
          <div class="lr-group" role="group" aria-label="画像观察范围">
            <button v-for="n in [7,30,90]" :key="n" :aria-pressed="days===n" @click="days=n">{{ n }} 天</button>
          </div>
        </template>
        <button @click="refresh()" :disabled="busy">{{ busy ? '加载中…' : '刷新' }}</button>
      </div>
    </header>
    <nav class="lr-tabs" aria-label="进度页栏目">
      <button v-for="(name,id) in tabs" :key="id" :aria-pressed="tab===id" @click="open(id)">{{ name }}</button>
    </nav>
    <p v-if="notice" role="status" class="lr-notice">{{ notice }}</p>
    <p v-if="error" role="alert" class="lr-notice">{{ error }} <button @click="refresh()">重试</button></p>
    <p class="lr-notice" v-for="warning in data?.warnings" :key="warning" role="status">{{ warning }}</p>
    <LearningHistory v-if="tab==='history'" :level="level" :version="String(refreshKey)" />
    <template v-else-if="data">
      <LearningToday v-if="tab==='today'" :data="data" :busy="busy" :options="options" @updated="refresh"
        @profile="open('profile',$event)" @history="open('history')" @settings="open('settings')">
        <slot />
      </LearningToday>
      <LearningProfile v-else-if="tab==='profile'" :data="data" :initial="selected" />
      <LearningSettings v-else :key="data.as_of+data.settings.version" :data="data" @changed="refresh" />
    </template>
    <p v-else-if="busy" role="status" class="lr-panel">正在整理学习记录…</p>
  </div>
</template>
