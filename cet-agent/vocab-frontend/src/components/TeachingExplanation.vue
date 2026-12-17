<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { activeMethod, setTeaching, teaching } from '@/composables/teaching'

const props = defineProps<{ text?:string|null, question:string, preview?:boolean }>()
const expanded = ref(false)
const index = ref(0)
const move = ref(0)
const showExample = ref(false)
const parts = computed(() => (props.text || '').split(/(?<=[。！？；])|(?<=[.!?])\s+/).map(s=>s.trim()).filter(Boolean))
const mode = computed(() => activeMethod.value?.id)
function switchMode(event: Event) {
  const select = event.target as HTMLSelectElement
  const next = select.value || null
  select.value = mode.value || ''
  if (next !== mode.value) void setTeaching(next)
}
watch([mode,()=>props.text,()=>props.question],()=>{expanded.value=showExample.value=false;index.value=move.value=0})
</script>

<template>
  <template v-if="!activeMethod || !text">{{text}}</template>
  <span v-else class="method-inline" @click.stop>
    <label v-if="!preview" class="method-picker">
      <strong>{{activeMethod.title}}</strong>
      <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="m2 4 4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>
      <select aria-label="切换全局讲解方式" :value="mode" :disabled="teaching.busy" @change="switchMode">
        <option value="">默认讲解</option>
        <option v-for="method in teaching.methods" :key="method.id" :value="method.id">{{method.title}}</option>
      </select>
    </label>
    <span v-if="teaching.failed" role="alert">切换失败，请重试。</span>
    <template v-if="mode==='style-socratic'">
      <span>{{question}}</span>
      <button type="button" :aria-expanded="expanded" @click="expanded=!expanded">{{expanded?'收起':'看讲解'}}</button>
      <span v-if="expanded">{{text}}</span>
    </template>
    <template v-else-if="mode==='style-exam'">
      <span>{{expanded?text:parts[0]}}</span>
      <button v-if="parts.length>1" type="button" @click="expanded=!expanded">{{expanded?'精简':'完整讲解'}}</button>
    </template>
    <template v-else-if="mode==='style-guided'">
      <span>{{question}}</span>
      <span v-for="(line,i) in parts.slice(0,index+1)" :key="i">{{i+1}}. {{line}}</span>
      <button v-if="index+1<parts.length" type="button" @click="index++">下一步</button>
    </template>
    <template v-else-if="activeMethod.workshop">
      <span>{{question}}</span>
      <button type="button" :aria-expanded="expanded" @click="expanded=!expanded">{{expanded?'收起讲解':'对照讲解'}}</button>
      <template v-if="expanded">
        <span v-for="(line,i) in parts.slice(0,index+1)" :key="i">{{line}}</span>
        <button v-if="index+1<parts.length" type="button" @click="index++">下一步</button>
      </template>
      <button type="button" :aria-expanded="showExample" @click="showExample=!showExample">{{showExample?'收起示范':'看方法示范'}}</button>
      <template v-if="showExample">
        <span>{{activeMethod.workshop.fit}}</span>
        <span>{{activeMethod.workshop.example}}</span>
        <span v-for="(line,i) in activeMethod.workshop.moves.slice(0,move+1)" :key="i">{{line}}</span>
        <button v-if="move<2" type="button" @click="move++">继续拆解</button>
        <span v-else>{{activeMethod.workshop.limit}}</span>
      </template>
    </template>
    <template v-else>
      <span>{{index+1}} / {{activeMethod.steps.length}}　{{activeMethod.steps[index]}}</span>
      <button v-if="index" type="button" @click="index--">上一步</button>
      <button v-if="index+1<activeMethod.steps.length" type="button" @click="index++">下一步</button>
      <button type="button" :aria-expanded="expanded" @click="expanded=!expanded">{{expanded?'收起讲解':'对照讲解'}}</button>
      <span v-if="expanded">{{text}}</span>
    </template>
  </span>
</template>

<style scoped>
.method-inline { display:block; margin-block:8px; padding:12px 14px; background:var(--cet-surface); color:var(--cet-text); border-left:3px solid var(--cet-brand); text-align:left; font:400 15px/1.65 var(--cet-font); overflow-wrap:anywhere; }
.method-picker { display:inline-flex; align-items:center; gap:5px; position:relative; max-width:100%; color:var(--cet-brand-deep); cursor:pointer; }
.method-picker select { position:absolute; inset:0; width:100%; height:100%; padding:0; opacity:0; cursor:pointer; }
.method-picker:focus-within { outline:2px solid var(--cet-brand); outline-offset:3px; }
.method-inline strong { color:var(--cet-brand-deep); font-weight:600; font-size:13px; text-overflow:ellipsis; overflow:hidden; white-space:nowrap; }
.method-inline span { display:block; margin-top:3px; }
.method-inline button { color:var(--cet-brand-deep); background:var(--cet-brand-tint); padding:6px 12px; border:0; border-radius:8px; font:500 13px var(--cet-font); cursor:pointer; margin:8px 6px 0 0; }
</style>
