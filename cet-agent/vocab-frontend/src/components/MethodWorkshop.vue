<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import type { Workshop } from '@/views/skillMarketData'
import { methodProgressKey } from '@/composables/chatSessions'
import { currentLevel, type CetLevel } from '@/composables/vocabSession'

const props = defineProps<{ lesson: Workshop, methodId: string, level?: CetLevel, coaching?:boolean }>()
const emit = defineEmits<{discuss:[question:string]}>()
const stage = ref(0)
const panel = ref<HTMLElement>()
const demo = ref(0)
const transcript = ref(false)
const voiceError = ref(false)
const speaking = ref(false)
const legacy = 'cet-method-drill-v1-' + props.methodId
const level = props.level ?? currentLevel()
const key = legacy + ':' + level
const choices = ref<number[][]>([[],[],[]])
const titles = ['辨认','应用','迁移']
const task = computed(()=>props.lesson.tasks[stage.value])
const answer = computed(()=>choices.value[stage.value]?.at(-1))
const solved = computed(()=>answer.value === task.value?.answer)
const wrong = computed(()=>choices.value.flatMap((a,i)=>a.length>1?[i]:[]))
const mastered = computed(()=>choices.value.filter((a,i)=>a[0]===props.lesson.tasks[i].answer).length)
const plan = ref([0,1,2])
const index = computed(()=>plan.value.indexOf(stage.value))
const review = ref(false)
const saved = ref(true)
const viewed = ref<number[]>([])
const evidence = ref('')
const passage = ref<HTMLElement>()
let speech: SpeechSynthesisUtterance | undefined

function remember() {
  try {
    localStorage.setItem(key,JSON.stringify({stage:stage.value,choices:choices.value,plan:plan.value,review:review.value,viewed:viewed.value}))
  } catch { saved.value=false }
}
try {
  methodProgressKey(localStorage, legacy, level)
  const raw = JSON.parse(localStorage.getItem(key) || 'null')
  const valid = (n:number)=>[0,1,2].includes(n)
  if (raw && Array.isArray(raw.choices) && raw.choices.length===3 &&
    raw.choices.every((a:unknown)=>Array.isArray(a)&&a.length<=3&&a.every(valid)) &&
    Array.isArray(raw.plan) && raw.plan.length && raw.plan.every(valid) &&
    (raw.stage===3 || raw.plan.includes(raw.stage))) {
    choices.value=raw.choices
    plan.value=raw.plan
    stage.value=raw.stage
    review.value=!!raw.review
    viewed.value=Array.isArray(raw.viewed)?raw.viewed.filter(valid):[]
  }
} catch { saved.value=false }

function stop() {
  if (speech) {
    speech.onend=speech.onerror=null
    window.speechSynthesis?.cancel()
    speech=undefined
    speaking.value=false
  }
}
function play(rate:number) {
  stop()
  if (!task.value?.audio) return
  if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) { voiceError.value=transcript.value=true; return }
  speech=new SpeechSynthesisUtterance(task.value.audio)
  speech.lang='en-US'
  speech.rate=rate
  speech.onend=()=>{speaking.value=false;speech=undefined}
  speech.onerror=()=>{speaking.value=false;speech=undefined;voiceError.value=transcript.value=true}
  speaking.value=true
  window.speechSynthesis.speak(speech)
}
onBeforeUnmount(stop)
watch(stage,()=>{stop();demo.value=0;voiceError.value=transcript.value=false;evidence.value=''})
function choose(i:number) {
  if (solved.value || choices.value[stage.value].includes(i)) return
  choices.value[stage.value].push(i)
  remember()
}
function move(next:number) {
  stage.value=next
  remember()
  nextTick(()=>{panel.value?.scrollIntoView?.({block:'nearest'});panel.value?.focus({preventScroll:true})})
}
function repeat(missed:boolean) {
  plan.value=missed?[...wrong.value]:[0,1,2]
  if (!plan.value.length) return
  review.value=missed
  viewed.value=[]
  for(const i of plan.value) choices.value[i]=[]
  demo.value=0
  move(plan.value[0])
}
function showMove() {
  if (!viewed.value.includes(stage.value)) viewed.value.push(stage.value)
  demo.value++
  remember()
}
function mark() {
  const selection=window.getSelection()
  if (!selection || selection.isCollapsed || !passage.value?.contains(selection.anchorNode)
      || !passage.value.contains(selection.focusNode)) return
  const value=selection.toString().trim()
  if (value && value.length<=120) evidence.value=value
}
function discuss() {
  const q=task.value
  const selected=answer.value
  const question=[
    '我正在练习这道题，请根据材料带我核对判断。',
    q.audio, q.prompt, ...q.options.map((text,i)=>'ABC'[i]+'. '+text),
    evidence.value && '我标出的依据是“'+evidence.value+'”。',
    selected!==undefined && '我选了 '+'ABC'[selected]+'。',
    solved.value?'请换个容易混淆的情境追问我一次，等我回答。':'请只追问一处关键依据，先让我自己判断。'
  ].filter(Boolean).join('\n')
  emit('discuss',question)
}
</script>

<template>
  <section class="workshop" ref="panel" tabindex="-1" aria-label="方法实练">
    <nav aria-label="练习进度">
      <span v-for="(name,i) in titles" :key="name" :class="{here:i===stage,done:choices[i].at(-1)===lesson.tasks[i].answer}">
        {{ name }}
      </span>
    </nav>
    <template v-if="stage!==3">
      <div class="course-quiz">
        <p class="prompt" ref="passage" @pointerup="mark" @keyup="mark">{{ task.prompt }}</p>
        <div v-if="task.audio" class="sound">
          <button type="button" @click="speaking ? stop() : play(1)">{{ speaking?'停止':'合成朗读' }}</button>
          <button type="button" @click="play(.76)">慢速</button>
          <button type="button" @click="transcript=!transcript">{{ transcript?'隐藏原文':'看原文' }}</button>
          <span v-if="voiceError" role="status">朗读暂不可用，可对照原文。</span>
          <p v-if="transcript" lang="en">{{ task.audio }}</p>
        </div>
        <div v-if="evidence" class="evidence">我的依据　<mark>{{ evidence }}</mark><button @click="evidence=''">清除</button></div>
        <small v-else-if="task.prompt.length>52">选中题干中的词句，标出你的依据</small>
        <button v-for="(option,i) in task.options" :key="stage+'-'+i" type="button" class="option"
          :aria-pressed="answer===i" @click="choose(i)" :disabled="solved || choices[stage].includes(i)"
          :class="{correct:solved&&i===answer,wrong:choices[stage].includes(i)&&i!==task.answer}">
          <b>{{ 'ABC'[i] }}</b><span>{{ option }}</span>
        </button>
        <div v-if="answer!==undefined" role="status" :class="solved?'feedback good':'feedback'">
          <strong>{{ solved?(choices[stage].length===1?'答对了':'已纠正'):'再想一想' }}</strong>
          {{ solved?task.why:task.hints[answer] }}
        </div>
        <button v-if="solved" type="button" class="forward" @click="move(plan[index+1]??3)">{{ index+1===plan.length?'查看复盘':'继续 · '+titles[plan[index+1]] }}</button>
      </div>
      <details class="walk" :key="stage" @toggle="!($event.target as HTMLDetailsElement).open && (demo=0)">
        <summary>看示范</summary>
        <p class="case">{{ lesson.example }}</p>
        <div v-for="(line,i) in lesson.moves.slice(0,demo)" :key="i" class="move"><b>{{ i+1 }}</b><span>{{ line }}</span></div>
        <button v-if="demo<lesson.moves.length" class="advance" type="button" @click="showMove">{{ demo?'下一步':'拆解这道题' }}</button>
      </details>
      <button v-if="coaching" type="button" class="discuss" @click="discuss">{{ solved?'请 AI 换题追问':'带上这道题问 AI' }}</button>
    </template>
    <section v-else class="result">
      <h4>{{ review?'本轮复练':'首次选对' }}　{{ review ? plan.filter(i=>choices[i].length===1).length+' / '+plan.length : mastered+' / 3' }}</h4>
      <div v-for="(drill,i) in lesson.tasks" :key="i" class="review-row">
        <strong>{{titles[i]}} · {{choices[i].length>1?'订正后答对':'一次答对'}}{{viewed.includes(i)?' · 看过示范':''}}</strong>
        <details><summary>回看题目和答案</summary>
          <p v-if="drill.audio" lang="en">{{drill.audio}}</p>
          <p>{{drill.prompt}}</p>
          <p v-for="(option,j) in drill.options" :key="j">{{'ABC'[j]}}　{{option}}{{j===drill.answer?'　✓':''}}</p>
        </details>
        <p v-for="miss in choices[i].slice(0,-1)" :key="miss">{{ 'ABC'[miss] }}　{{ drill.hints[miss] }}</p>
        <p>{{drill.why}}</p>
      </div>
      <button v-if="wrong.length" class="forward" @click="repeat(true)">只练错题 · {{wrong.length}}</button>
      <button class="advance" @click="repeat(false)">全部重练</button>
    </section>
    <div class="bounds">
      <p><strong>适合</strong>{{ lesson.fit }}</p>
      <p><strong>留意</strong>{{ lesson.limit }}</p>
    </div>
    <small v-if="!saved">浏览器暂时无法保存练习进度。</small>
  </section>
</template>

<style scoped>
.workshop { display:grid; gap:14px; min-width:0; color:var(--cet-text); font:15px/1.64 var(--cet-font); overflow-wrap:anywhere; }
.workshop:focus { outline:0; }
.workshop p,.workshop h4 { margin:0; color:inherit; font-size:inherit; white-space:pre-line; }
.workshop nav { display:flex; gap:5px; font-size:14px; }
.workshop nav span { flex:1; padding:4px 0; border-bottom:3px solid var(--cet-line); color:var(--cet-muted); }
.workshop nav .here { color:var(--cet-brand-deep); font-weight:650; border-color:var(--cet-brand); }
.workshop nav .done { border-color:#138675; }
.course-quiz,.walk[open],.bounds,.result,.review-row { display:grid; gap:9px; min-width:0; }
.workshop button { color:var(--cet-brand-deep); background:transparent; border:0; font:550 14px/1.5 var(--cet-font); padding:6px 0; cursor:pointer; text-align:left; }
.workshop button:focus-visible,summary:focus-visible { outline:2px solid var(--cet-brand); outline-offset:2px; }
.workshop .option { display:flex; align-items:baseline; gap:12px; padding:10px 13px; border:1px solid var(--cet-line); border-radius:9px; background:var(--cet-surface); color:var(--cet-text); white-space:normal; }
.option b { color:var(--cet-brand-deep); }
.option:enabled:hover { background:var(--cet-brand-tint); border-color:var(--cet-brand); }
.option:disabled { opacity:1; cursor:default; }
.workshop .wrong { border-color:#ca7444; background:color-mix(in srgb,#cc793a 8%,var(--cet-surface)); }
.workshop .correct { border-color:#138675; background:color-mix(in srgb,#138675 10%,var(--cet-surface)); }
.workshop .prompt { font-size:16px; user-select:text; color:var(--cet-ink); }
.workshop small,.bounds { font-size:13px; color:var(--cet-muted); }
.feedback { padding:9px 12px; border-left:3px solid #ca7444; background:var(--cet-surface-2); }
.feedback.good { border-color:#138675; }
.feedback strong,.bounds strong { margin-right:9px; color:var(--cet-ink); }
.workshop .forward { color:white; background:#2059bd; padding:9px 16px; border-radius:8px; justify-self:start; }
.workshop .advance,.walk summary { cursor:pointer; color:var(--cet-brand-deep); font-weight:620; }
.workshop .discuss,.review-row summary { justify-self:start; color:var(--cet-brand-deep); cursor:pointer; }
.workshop .case,.walk .move,.review-row { padding:10px 12px; background:var(--cet-surface-2); border-radius:6px; font-size:14px; }
.walk .move { display:flex; gap:12px; margin-top:6px; }
.walk .move b { color:var(--cet-brand-deep); }
.walk summary { padding-block:4px; }
.sound,.evidence { display:flex; flex-wrap:wrap; gap:8px 14px; align-items:center; }
.sound p { width:100%; }
.evidence mark { padding-inline:4px; color:#392b0f; background:#fff2ad; }
.bounds { border-top:1px solid var(--cet-line); padding-top:10px; }
</style>
