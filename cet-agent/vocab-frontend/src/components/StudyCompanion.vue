<script setup lang="ts">
import RhineIcon from './RhineIcon.vue'
import { computed, onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { CET_EXAMS, STUDY_LINES, examCountdown, nextStudyLine, type CetBook } from '@/config/cetStudy'

const props = defineProps<{ book: CetBook }>()
const host = ref<HTMLElement>()
const now = ref(Date.now())
const lineIndex = ref(nextStudyLine(-1))
const line = computed(() => STUDY_LINES[lineIndex.value])
const exam = computed(() => CET_EXAMS[props.book])
const remaining = computed(() => examCountdown(props.book, now.value))
const dateLabel = computed(() => new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai', month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
}).format(new Date(exam.value.startsAt)))
const two = (n: number) => String(n).padStart(2, '0')
let timer: ReturnType<typeof setInterval> | undefined
let observer: IntersectionObserver | undefined
let visible = typeof IntersectionObserver === 'undefined'
function stop() { clearInterval(timer); timer = undefined }
function sync() {
  stop()
  now.value = Date.now()
  if (visible && !document.hidden && remaining.value.state !== 'finished') {
    timer = setInterval(() => {
      now.value = Date.now()
      if (remaining.value.state === 'finished') stop()
    }, 1000)
  }
}
watch(() => props.book, sync)
onMounted(() => {
  document.addEventListener('visibilitychange', sync)
  if (typeof IntersectionObserver !== 'undefined') {
    observer = new IntersectionObserver(entries => { visible = entries.some(entry => entry.isIntersecting); sync() })
    if (host.value) observer.observe(host.value)
  }
  sync()
})
onBeforeUnmount(() => { stop(); observer?.disconnect(); document.removeEventListener('visibilitychange', sync) })
</script>

<template>
  <aside ref="host" class="study-companion" aria-label="备考时光">
    <section class="exam-clock" :aria-label="`${exam.label} 考试倒计时`">
      <div class="exam-caption"><span>{{ exam.label }} 笔试</span>
        <a class="calendar-link" :href="exam.source" target="_blank" rel="noopener noreferrer" title="查看考试安排">
          <RhineIcon name="calendar" /><time :datetime="exam.startsAt">{{ dateLabel }}</time>
        </a>
      </div>
      <div v-if="remaining.state === 'upcoming'" class="exam-digits" role="timer" aria-live="off" :aria-label="`距离考试 ${remaining.days} 天 ${remaining.hours} 小时 ${remaining.minutes} 分钟 ${remaining.seconds} 秒`">
        <span><strong>{{ remaining.days }}</strong><small>天</small></span>
        <span><strong>{{ two(remaining.hours) }}</strong><small>时</small></span>
        <span><strong>{{ two(remaining.minutes) }}</strong><small>分</small></span>
        <span class="exam-seconds"><strong>{{ two(remaining.seconds) }}</strong><small>秒</small></span>
      </div>
      <div v-else class="exam-status" role="status"><strong>{{ remaining.state === 'ongoing' ? '考试进行中' : '本次考试已结束' }}</strong><span>{{ remaining.state === 'ongoing' ? '愿你落笔从容。' : '把积累带到下一程。' }}</span></div>
      <RouterLink to="/exam-letter" class="exam-letter">
        <RhineIcon name="mail" />
        考前寄语
      </RouterLink>
    </section>
    <section class="study-line" aria-label="给今天的自己">
      <div class="line-heading"><span>给今天的自己</span><button type="button" aria-label="换一句鼓励" title="换一句" @click="lineIndex = nextStudyLine(lineIndex)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M19 8a8 8 0 0 0-13-2L3 9m0-5v5h5M5 16a8 8 0 0 0 13 2l3-3m0 5v-5h-5" stroke-linecap="round" stroke-linejoin="round" /></svg></button></div>
      <Transition name="study-line" mode="out-in"><div :key="lineIndex" class="line-copy" aria-live="polite"><p lang="en">{{ line[0] }}</p><p>{{ line[1] }}</p></div></Transition>
    </section>
  </aside>
</template>

<style scoped>
.study-companion { display: grid; grid-template-columns: minmax(0, .95fr) minmax(0, 1.2fr); gap: 28px; padding: 22px 24px; color: var(--cet-ink); background: linear-gradient(118deg, var(--cet-card-bg), var(--cet-body-bg)); border: 1px solid var(--cet-card-border); border-radius: 20px; box-shadow: inset 0 1px 0 #fff, 0 10px 32px -24px #8ca5c8; font: 16px/1.5 var(--cet-font); }
.exam-caption, .line-heading { display: flex; justify-content: space-between; align-items: center; gap: 12px; color: var(--cet-muted); font-size: 14px; }
.exam-caption span { font-weight:600; font-size:16px; color:var(--cet-ink); }
.exam-caption { flex-wrap:wrap; gap:6px; }
.exam-caption .calendar-link { display:inline-flex; align-items:center; gap:7px; padding:3px 14px 3px 7px; white-space:nowrap; border-radius:12px; }
.exam-caption time { font-weight:600; font-variant-numeric:tabular-nums; }
.exam-clock a img { transition:transform .25s var(--cet-ease); }
.exam-clock a:hover img { transform:translateY(-3px) rotate(-6deg); }
.exam-clock .exam-letter {
  display: inline-flex; align-items: center; gap: 9px; margin-top: 14px;
  min-height: 44px; padding: 2px 19px 2px 10px; border-radius: 10px;
  background: var(--cet-brand); color: var(--cet-brand-fg); font-weight: 600; font-size: 15px;
}
.exam-clock .exam-letter:hover { background: var(--cet-brand-deep); }
.exam-digits { display: flex; align-items: baseline; gap: 20px; margin-top: 5px; }
.exam-digits > span { display: flex; align-items: baseline; gap: 5px; }
.exam-digits strong { font: 400 40px/1.1 var(--cet-serif); font-variant-numeric: tabular-nums; letter-spacing: -.03em; }
.exam-digits small { color: var(--cet-muted); font-size: 14px; }
.exam-seconds { color: var(--cet-muted); }
.exam-status { display: grid; gap: 6px; padding-top: 10px; }
.exam-status strong { font-size: 22px; font-weight: 500; }
.exam-status span { color: var(--cet-muted); }
.study-line { border-left: 1px solid var(--cet-card-border); padding-left: 28px; }
.line-heading button { display: grid; place-items: center; width: 44px; height: 44px; margin: -10px -8px; border: 0; border-radius: 50%; background: transparent; color: var(--cet-brand); cursor: pointer; }
.line-heading button:hover { background: var(--cet-surface-2); }
.line-heading svg { width: 18px; height: 18px; }
.line-copy { min-height: 66px; }
.line-copy p { margin: 8px 0 0; }
.line-copy p[lang] { font: 400 24px/1.2 var(--cet-serif); letter-spacing: -.015em; color: var(--cet-ink); }
.line-copy p + p { font-size: 16px; color: var(--cet-muted); }
.study-companion :is(a, button):focus-visible { outline: 2px solid var(--cet-brand); outline-offset: 3px; }
.study-line-enter-active, .study-line-leave-active { transition: opacity 140ms ease, transform 140ms ease; }
.study-line-enter-from, .study-line-leave-to { opacity: 0; transform: translateY(3px); }
@media (max-width: 720px) { .study-companion { grid-template-columns: minmax(0, 1fr); padding: 18px 20px; gap: 18px; } .study-line { border-left: 0; border-top: 1px solid var(--cet-card-border); padding: 18px 0 0; } .exam-digits { gap: 24px; } }
@media (max-width: 360px) { .exam-digits { gap: 16px; } .exam-digits strong { font-size: 34px; } .exam-caption { flex-wrap: wrap; gap: 0 12px; } }
@media (prefers-reduced-motion: reduce) { .study-line-enter-active, .study-line-leave-active { transition: none; } .study-line-enter-from, .study-line-leave-to { transform: none; } }
</style>
