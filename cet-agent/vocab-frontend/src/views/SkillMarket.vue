<script setup lang="ts">
import { trackLearning } from '@/utils/learningTrail'
import { computed, nextTick, onMounted, onUnmounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import MethodWorkshop from '@/components/MethodWorkshop.vue'
import TopNav from '@/components/TopNav.vue'
import Icon from './SkillGlyph.vue'
import { applyTeachingCatalog } from '@/composables/teaching'
import { currentLevel } from '@/composables/vocabSession'
import TeachingExplanation from '@/components/TeachingExplanation.vue'
import { categories, download, parseMethod, request, setTeaching, type SkillMarket, type Course, type Job, type Method, type Skill } from './skillMarketData'

const router = useRouter()
const level = ref(currentLevel())
const skills = ref<Skill[]>([])
const jobs = ref<Job[]>([])
const activeId = ref<string | null>(null)
const installed = computed(() => skills.value.filter(s => s.installed))
const active = computed(() => installed.value.find(s => s.id === activeId.value))
const switching = ref(false)
const loading = ref(true)
const loadError = ref('')
const error = ref('')
const busy = ref('')
const message = ref('')
const tabs = ['全部', 'B 站精选', 'Top 10', '已安装', '我的'] as const
const tab = ref<typeof tabs[number]>('全部')
const filter = ref('')
const query = ref('')
const lessons = computed(() => skills.value.filter(s => s.course))
const creators = computed(() => [...new Set(lessons.value.map(s => s.course!.teacher))])
const ranking = computed(() => {
  const sorted = [...lessons.value].sort((a,b) => b.course!.views - a.course!.views)
  return sorted.filter((s,i) => sorted.findIndex(t=>t.course!.teacher === s.course!.teacher)===i).slice(0,10)
})
const groups = computed(() => ({
  '全部': [...lessons.value, ...skills.value.filter(s=>!s.course)],
  'B 站精选': lessons.value, 'Top 10': ranking.value, '我的': skills.value.filter(s=>s.mine), '已安装': installed.value,
}))
const scoped = computed(() => groups.value[tab.value])
const teacher = ref('')
const opened = ref(0)
function duration(seconds: number) {
  return [Math.floor(seconds/3600), Math.floor(seconds/60)%60, seconds%60]
    .slice(seconds>=3600?0:1).map(v=>String(v).padStart(2,'0')).join(':')
}
function normalize(s: string) {
  return s.toLowerCase().replace(/\s+/g,'').replace('刘晓燕','刘晓艳')
    .replace(/教过(?:外国人?|老外)的英语老师/g,'教过老外的英文老师')
}
const visible = computed(() => {
  const q = normalize(query.value)
  return scoped.value.filter(s => (!teacher.value || s.course?.teacher===teacher.value) &&
    (!filter.value || s.category === filter.value) &&
    [s.title,s.summary,s.author,s.source,s.category,s.course?.teacher,s.course?.account,s.course?.video,s.workshop?.fit,s.workshop?.example,...s.steps]
      .some(v=>v && normalize(v).includes(q)))
})
function reset(value: typeof tabs[number] = '全部') {
  tab.value = value
  teacher.value = filter.value = query.value = ''
}

const course = reactive<Course>({ url: '', title: '', category: '综合', notes: '' })
const expanded = ref(false)
const notes = ref<HTMLTextAreaElement>()
const drafts = new Map<string, Course>()
const focusJob = ref('')
const jobText = { queued: '排队中', running: '提取中', done: '已完成', failed: '提取失败' }
const pending = (job: Job) => job.status === 'queued' || job.status === 'running'
const activeJobs = computed(() => jobs.value.filter(pending))
const recent = computed(() => jobs.value.find(j => j.id === focusJob.value) || activeJobs.value[0])
const modal = ref<HTMLDialogElement>()
const mode = ref<'detail' | 'history' | 'import' | 'publish' | 'remove'>('detail')
const selectedId = ref('')
const selected = computed(() => skills.value.find(s => s.id === selectedId.value))
const author = ref('')
const rights = ref(false)
const imported = ref<Method>()
const visibility = { builtin: '内置', private: '私有', public: '公开' }
const nameOf = (s: Skill) => s.author || (s.visibility === 'builtin' ? 'CET Agent' : s.mine ? '我' : '社区作者')
const titles = { detail: '方法详情', history: '提取记录', import: '导入方法', publish: '发布设置', remove: '删除方法' }
let timer = 0
let noticeTimer = 0
let revision = 0
let disposed = false

function notify(text: string) {
  message.value = text
  clearTimeout(noticeTimer)
  noticeTimer = window.setTimeout(() => { message.value = '' }, 3200)
}
function reason(e: unknown) {
  if (e instanceof TypeError || e instanceof DOMException) return '网络连接异常，请稍后重试。'
  return e instanceof Error ? e.message : '操作失败，请重试。'
}
async function refresh() {
  const current = ++revision
  clearTimeout(timer)
  try {
    const list = await request<SkillMarket>()
    if (disposed || current !== revision) return
    if (!Array.isArray(list?.skills) || !Array.isArray(list?.jobs)) throw new Error('暂时无法读取方法列表。')
    applyTeachingCatalog(list)
    skills.value = list.skills
    activeId.value = list.active_id ?? null
    jobs.value = list.jobs
    if (loading.value && !activeJobs.value.length && jobs.value[0]?.status === 'failed') focusJob.value = jobs.value[0].id
    for (const job of list.jobs) if (job.status === 'done') drafts.delete(job.id)
    loadError.value = ''
  } catch (e) {
    if (current === revision) {
      loadError.value = reason(e)
      activeId.value = null
      skills.value = []
      jobs.value = []
    }
  } finally {
    if (current === revision && !disposed) {
      loading.value = false
      if (activeJobs.value.length || loadError.value) timer = window.setTimeout(refresh, loadError.value ? 6000 : 1800)
    }
  }
}
function syncTeaching() {
  if (!busy.value && !loading.value) void refresh()
}
onMounted(() => {
  window.addEventListener('focus', syncTeaching)
  window.addEventListener('cet-teaching-changed', syncTeaching)
  void refresh()
})
onUnmounted(() => {
  window.removeEventListener('focus', syncTeaching)
  window.removeEventListener('cet-teaching-changed', syncTeaching)
  disposed = true
  revision++
  clearTimeout(timer)
  clearTimeout(noticeTimer)
  drafts.clear()
})
async function act(key: string, work: () => Promise<void>) {
  if (busy.value) return
  busy.value = key
  error.value = ''
  try {
    await work()
  } catch (e) {
    error.value = reason(e)
  } finally {
    busy.value = ''
  }
}
function show(view: typeof mode.value, id = '') {
  error.value = ''
  opened.value++
  if (id) selectedId.value = id
  if (view === 'publish') {
    author.value = selected.value?.author || ''
    rights.value = false
  }
  if (view === 'import') imported.value = undefined
  mode.value = view
  modal.value?.showModal()
  if (modal.value) modal.value.scrollTop = 0
}
function close() {
  modal.value?.close()
  error.value = ''
}
function retry(job: Job) {
  close()
  const draft = drafts.get(job.id)
  if (draft) Object.assign(course, draft)
  expanded.value = true
  nextTick(() => {
    notes.value?.focus()
    notes.value?.scrollIntoView({ block: 'center' })
  })
}
function extract() {
  const data: Course = { title: course.title.trim(), url: course.url.trim(), notes: course.notes.trim(), category: course.category }
  if (!data.url && !data.notes) {
    error.value = '请填写 B 站课程链接、BV 号，或粘贴笔记 / 字幕。'
    expanded.value = true
    return
  }
  act('extract', async () => {
    const job = await request<Job>('/extract', data)
    if (!job?.id) throw new Error('未收到任务编号，请先查看提取记录。')
    focusJob.value = job.id
    drafts.set(job.id, data)
    jobs.value = [job, ...jobs.value.filter(j => j.id !== job.id)]
    Object.assign(course, { url: '', title: '', notes: '', category: '综合' })
    expanded.value = false
    await refresh()
  })
}
async function refreshTeaching() {
  await refresh()
  window.dispatchEvent(new Event('cet-teaching-changed'))
}
function chooseTeaching(id: string | null) {
  if (id === activeId.value || loadError.value || (id && !installed.value.some(s => s.id === id))) return
  act('teaching', async () => {
    switching.value = true
    message.value = ''
    try {
      const updated = await setTeaching(id)
      await refreshTeaching()
      if (loadError.value) return
      if (updated.active_id !== id || (active.value?.id ?? null) !== id) {
        throw new Error('当前讲解方式已变更，请重新选择。')
      }
      notify(id ? '已切换全局讲解方式' : '已恢复默认讲解')
    } catch (e) {
      await refresh()
      throw e
    } finally {
      switching.value = false
    }
  })
}
function switchTeaching(event: Event) {
  const input = event.target as HTMLSelectElement
  const next = input.value || null
  input.value = active.value?.id ?? ''
  chooseTeaching(next)
}
function change(s: Skill, action: 'install' | 'publish' | 'remove') {
  if (action !== 'install' && !s.mine) return
  const publishing = s.visibility !== 'public'
  if (action === 'publish' && publishing && (!author.value.trim() || !rights.value)) return
  act(s.id, async () => {
    const path = '/' + encodeURIComponent(s.id)
    if (action === 'install') {
      await request(path + '/install', { installed: !s.installed })
      if (!s.installed) trackLearning('skills', 'mark', level.value, { mode: 'install' })
      notify(s.installed ? '已卸载方法' : '已安装，点击「去带练」开始练习')
    } else if (action === 'publish') {
      await request(path + '/publish', { public: publishing, author: publishing ? author.value.trim() : s.author })
      show('detail')
      notify(publishing ? '已发布到方法市场' : '已转为私有')
    } else {
      await request(path, undefined, true)
      close()
      notify('方法已删除')
    }
    await refreshTeaching()
  })
}
function practice(s: Skill) {
  if (!busy.value && installed.value.some(item => item.id === s.id)) {
    trackLearning('skills', 'start', level.value, { mode: 'guided' })
    router.push({ path: '/', query: { skill: s.id } })
  }
}
async function readFile(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  input.value = ''
  imported.value = undefined
  await act('file', async () => {
    if (file.size > 1024 * 1024) throw new Error('请选择小于 1 MB 的方法 JSON 文件。')
    imported.value = parseMethod(await file.text())
  })
}
function saveImport() {
  if (!imported.value) return
  act('import', async () => {
    const item = await request<Skill>('/import', imported.value)
    reset('我的')
    await refresh()
    show('detail', item.id)
    notify('已导入「我的」，仅自己可见')
  })
}
</script>

<template>
  <div class="skill-market">
    <TopNav active="skills" @level-change="level = $event" />
    <main class="market-page">
      <header class="market-head">
        <div class="brand-line"><h1>方法市场</h1><span>方法即插件</span></div>
        <div class="actions">
          <button class="ghost" @click="show('history')"><Icon name="history" />提取记录<b v-if="activeJobs.length">{{ activeJobs.length }}</b></button>
          <button class="outline" @click="show('import')"><Icon name="upload" />导入 JSON</button>
        </div>
      </header>

      <section class="teaching-bar" :class="{ enabled: active }" aria-labelledby="teaching-label" :aria-busy="switching">
        <div class="teaching-icon"><Icon :name="active?.id.startsWith('style-') ? active.id : active?.category || 'teaching'"/></div>
        <div class="teaching-current">
          <div class="teaching-name">
            <h2 id="teaching-label">全局讲解</h2>
            <strong role="status">{{ loading ? '正在加载…' : loadError ? '暂时无法同步' : switching ? '切换中…' : active?.title || '默认讲解' }}</strong>
          </div>
          <p v-if="!active">{{ installed.length ? '切换后，各科讲解会跟着变。' : '先安装一个方法，再选择「设为全局讲解」。' }}</p>
          <details v-else class="try-method">
            <summary>试讲 · fewer errors 和 a drop in mistakes</summary>
            <TeachingExplanation preview text="两处都表示错误变少。errors 和 mistakes 表达同一个意思，fewer 对应 a drop in。找证据时，名词和数量变化的方向都要对上。" question="errors 和 mistakes 都表示错误。哪两处词能证明数量变化的方向也相同？"/>
          </details>
        </div>
        <div class="teaching-controls">
          <label class="switcher" :class="{ unavailable: !installed.length || loading || loadError }">
            <Icon name="switch"/>
            {{ installed.length ? '切换方法' : '暂无已安装方法' }}
            <select aria-label="切换全局讲解方式" :value="active?.id || ''" :disabled="!!busy || loading || !!loadError || !installed.length" @change="switchTeaching">
              <option value="">默认讲解</option>
              <option v-for="s in installed" :key="s.id" :value="s.id">{{ s.title }} · {{ s.category }} · {{ nameOf(s) }}</option>
            </select>
          </label>
          <button class="reset-teaching" :disabled="!active || !!busy" @click="chooseTeaching(null)"><Icon name="restore"/>恢复默认</button>
        </div>
      </section>

      <form class="studio" @submit.prevent="extract">
        <svg class="studio-art" aria-hidden="true" viewBox="0 0 320 180" fill="none">
          <defs>
            <linearGradient id="market-face" x2=".85" y2="1">
              <stop stop-color="#83beff"/><stop offset="1" stop-color="#2e63d8"/>
            </linearGradient>
            <linearGradient id="market-side">
              <stop stop-color="#608af5"/><stop offset=".54" stop-color="#2853bd"/><stop offset="1" stop-color="#507fe5"/>
            </linearGradient>
          </defs>
          <g stroke="#5c8fe2" stroke-opacity=".35" stroke-dasharray="4 5">
            <path d="M0 99 185 10l157 76M32 167 320 29M95 179 320 71M82 13l238 119M0 24l305 156M5 75l205 106"/>
          </g>
          <path fill="#3266ce" opacity=".15" d="m77 128 98-44 101 46-93 45Z"/>
          <g v-for="(y,i) in [48,24,0]" :key="y" :transform="'translate(0 '+y+')'">
            <path d="M91 62v10q0 4 6 7l72 35q9 4 18 0l73-35q6-3 6-7V62" :fill="i===2?'url(#market-side)':i?'#80a6ef':'#aac6f6'"/>
            <path d="m97 56 72-35q9-4 18 0l73 35q12 6 0 12l-73 35q-9 4-18 0L97 68q-12-6 0-12Z" :fill="i===2?'url(#market-face)':'#e8f4ff'" stroke="#fff" stroke-width="1.5"/>
          </g>
          <path d="m131 63 17-8q-17-9-4-15 11-5 25 5l17-8 17 9q-18 9-2 15 9 4 22-5l14 7-20 10q-10-8-21-3-12 6 3 12l-15 7-19-9q15-8 2-14-8-4-20 5Z" fill="#fff"/>
          <path d="M68 39q1 14 14 15-13 1-14 15-1-14-14-15 13-1 14-15ZM264 111q2 16 17 17-15 2-17 17-2-15-17-17 15-1 17-17Z" fill="#ffbb47"/>
          <path d="m260 18 15 7v16l-15 7-15-7V25Z" fill="#749ff1"/><path d="m260 18 15 7-15 8-15-8Z" fill="#cdeaff"/>
        </svg>
        <div class="studio-body">
          <h2>从 B 站课程提取方法</h2>
          <p>把好课整理成可带练的步骤，后台提取，默认仅自己可见。</p>
          <div class="source-row">
            <label class="entry"><Icon name="link"/><input v-model="course.url" :disabled="busy==='extract'" aria-label="B 站链接或 BV 号" placeholder="粘贴 B 站视频链接或 BV 号" /></label>
            <button class="primary" :disabled="!!busy"><Icon name="spark"/>{{ busy==='extract'?'提交中':'一键提取' }}</button>
          </div>
          <button type="button" class="extras" :aria-expanded="expanded" @click="expanded=!expanded">
            <Icon name="notes"/>{{ expanded ? '收起设置' : course.notes.trim() ? '已添加笔记 / 字幕' : '粘贴笔记或字幕' }}<span v-if="!expanded">· {{ course.category }} · 设置名称</span>
            <Icon name="back"/>
          </button>
        </div>
        <fieldset v-if="expanded" :disabled="busy==='extract'" class="extra-fields">
          <label>方法名称<input v-model="course.title" placeholder="留空自动命名" /></label>
          <label>分类<select v-model="course.category"><option v-for="c in categories" :key="c">{{ c }}</option></select></label>
            <label>课程笔记或字幕<textarea ref="notes" v-model="course.notes" maxlength="30000" rows="5" placeholder="也可单独粘贴笔记或字幕，无需填写链接。请勿粘贴个人隐私信息。" /></label>
          <button class="primary" :disabled="!!busy">{{ busy==='extract'?'提交中':'开始提取' }}</button>
        </fieldset>
      </form>

      <div v-if="recent" class="activity" role="status">
        <i v-if="pending(recent)" class="spinner"/>
        <strong>{{ jobText[recent.status] }}</strong>
        <span>{{ recent.message }}</span>
        <button v-if="recent.status==='failed'" class="soft" @click="retry(recent)">补充笔记重试</button>
        <button v-else-if="recent.skill_id && skills.some(s=>s.id===recent?.skill_id)" class="soft" @click="show('detail',recent.skill_id)">查看方法</button>
        <button v-else-if="pending(recent)" class="ghost" @click="show('history')">查看进度</button>
        <button v-if="!pending(recent)" aria-label="收起提取结果" @click="focusJob=''"><Icon name="close"/></button>
      </div>
      <div v-if="loadError" class="activity warning" role="alert"><span>{{ loadError }}</span><button @click="refresh">重新加载</button></div>
      <section class="toolbar" aria-label="查找方法">
        <div class="tabs">
          <button v-for="item in tabs" :key="item" :aria-pressed="tab===item" @click="reset(item)">{{ item }}<small v-if="item!=='Top 10'">{{ groups[item].length }}</small></button>
        </div>
        <label class="entry"><Icon name="search"/><input v-model="query" type="search" placeholder="搜老师、课程、方法或 BV 号" aria-label="搜索方法、作者或步骤"/></label>
      </section>
      <div v-if="tab==='Top 10' && ranking.length" class="rank-note">
        {{ ranking[0].course!.date }} · 从收录的 {{ creators.length }} 位 UP 主中，每人取播放量最高的一门课，按投稿总播放量排序。
      </div>
      <div class="categories" role="group" aria-label="按分类筛选">
        <button v-for="c in ['',...categories]" :key="c" :aria-pressed="filter===c" @click="filter=c">{{ c || '全部分类' }}</button>
        <select v-if="tab!=='Top 10' && scoped.some(s=>s.course)" class="teachers" aria-label="选择授课老师" v-model="teacher">
          <option value="">全部老师</option>
          <option v-for="name in creators.filter(n=>scoped.some(s=>s.course?.teacher===n))" :key="name">{{ name }}</option>
        </select>
      </div>
      <div v-if="loading" class="empty" role="status"><i class="spinner"/>正在加载方法…</div>
      <div v-else-if="visible.length" class="market-grid">
        <article v-for="s in visible" :key="s.id" class="plugin" :class="{'course-card':s.course}">
          <div v-if="s.course" class="course-label">
            <strong v-if="tab==='Top 10'">{{ String(ranking.indexOf(s)+1).padStart(2,'0') }}</strong>
            <span>{{ s.course.teacher }}</span>
            <small v-if="tab==='Top 10'">{{ s.course.views.toLocaleString('zh-CN') }} 播放</small>
            <small v-else>原课 {{ duration(s.course.seconds) }}</small>
          </div>
          <div class="identity">
            <Icon :name="s.id.startsWith('style-') ? s.id : s.category"/>
            <div>
              <h2><button class="open" @click="show('detail',s.id)">{{ s.title }}</button></h2>
              <div v-if="s.course" class="byline"><span>{{ s.category }}</span><span>带练 {{s.course.minutes}} 分钟</span><small>自主练习</small></div>
              <div v-else class="byline"><span>{{ s.category }}</span><span>{{ nameOf(s) }}</span><small>{{ visibility[s.visibility] }}</small></div>
            </div>
          </div>
          <p>{{ s.summary }}</p>
          <footer :class="{ installed: s.installed }">
            <span><Icon name="steps"/>{{ s.workshop?'示范 + 3 题':s.steps.length+' 步' }}</span>
            <button v-if="s.workshop&&!s.installed" class="trial" @click="show('detail',s.id)">开始练习</button>
            <span v-else-if="!s.installed"><Icon name="download"/>{{ s.installs.toLocaleString() }} 安装</span>
            <span v-else-if="active?.id===s.id" class="live-tag"><Icon name="check"/>全局生效中</span>
            <button v-else class="activate" :disabled="!!busy || !!loadError" @click="chooseTeaching(s.id)">设为全局讲解</button>
            <button v-if="s.installed" class="soft" :disabled="!!busy" @click="practice(s)">去带练<Icon name="arrow"/></button>
            <button v-else class="install" :disabled="!!busy" @click="change(s,'install')"><Icon name="plus"/>{{ busy===s.id?'安装中':'安装' }}</button>
          </footer>
        </article>
      </div>
      <div v-else-if="!loadError" class="empty">
        <Icon name="search"/>
        <h2>{{ query || filter ? '没有匹配的方法' : tab==='已安装'?'还没有安装方法':tab==='我的'?'还没有自己的方法':'暂时没有方法' }}</h2>
        <button v-if="query || filter || teacher" class="soft" @click="reset(tab)">清除搜索和分类</button>
        <button v-else-if="tab==='已安装'" class="soft" @click="reset()">浏览全部方法</button>
        <button v-else class="soft" @click="show('import')">导入方法</button>
      </div>
      <div v-if="!modal?.open && (error || message)" class="toast" :role="error?'alert':'status'">
        {{ error || message }}<button aria-label="关闭提示" @click="error=message=''"><Icon name="close"/></button>
      </div>
    </main>

    <dialog ref="modal" aria-labelledby="market-dialog" :class="{wide:selected?.workshop&&mode==='detail'}" @close="selectedId=''" @cancel="error=''" @click.self="close">
      <div class="dialog-inner">
        <header>
          <button v-if="mode==='publish'||mode==='remove'" aria-label="返回详情" @click="show('detail')"><Icon name="back"/></button>
          <h2 id="market-dialog">{{ titles[mode] }}</h2>
          <button aria-label="关闭" @click="close"><Icon name="close"/></button>
        </header>
        <template v-if="mode==='history'">
          <p v-if="!jobs.length">暂无提取记录。粘贴课程链接或笔记后，可在这里查看进度。</p>
          <div v-for="job in jobs" :key="job.id" class="job">
            <strong><i v-if="pending(job)" class="spinner"/>{{ jobText[job.status] }} · {{ skills.find(s=>s.id===job.skill_id)?.title || drafts.get(job.id)?.title || job.id.slice(-8) }}</strong>
            <p>{{ job.message }}</p>
            <button v-if="job.status==='failed'" class="soft" @click="retry(job)">粘贴笔记或字幕重试</button>
            <button v-else-if="job.skill_id && skills.some(s=>s.id===job.skill_id)" class="soft" @click="show('detail',job.skill_id)">查看方法</button>
          </div>
        </template>
        <template v-else-if="mode==='import'">
          <p>选择方法市场导出的 JSON 文件。导入后保存在「我的」，默认仅自己可见。</p>
          <label class="file">选择 JSON 文件<input type="file" accept=".json,application/json" :disabled="!!busy" @change="readFile"/></label>
          <template v-if="imported">
            <h3>{{ imported.title }} · {{ imported.category }}</h3>
            <p>{{ imported.author }} · {{ imported.version }} · {{ imported.source }}</p>
            <p>{{ imported.summary }}</p>
            <ol><li v-for="(step,i) in imported.steps" :key="i">{{ step }}</li></ol>
            <p v-if="imported.workshop">含完整示范和三轮练习</p>
            <button class="primary" :disabled="!!busy" @click="saveImport">确认导入</button>
          </template>
        </template>
        <template v-else-if="selected">
          <div class="identity">
            <Icon :name="selected.id.startsWith('style-') ? selected.id : selected.category"/>
            <div><h3>{{ selected.title }}</h3><p>{{ selected.category }} · {{ nameOf(selected) }} · {{ selected.version }} · {{ visibility[selected.visibility] }}</p></div>
          </div>
          <template v-if="mode==='remove'">
            <p>确定删除这个方法吗？删除后无法恢复。</p>
            <button class="danger" :disabled="!!busy" @click="change(selected,'remove')">确认删除</button>
          </template>
          <template v-else>
            <p>{{ selected.summary }}</p>
            <MethodWorkshop v-if="selected.workshop && mode==='detail'" :key="level+':'+opened" :level="level" :lesson="selected.workshop" :method-id="selected.id"/>
            <div v-if="selected.course" class="lesson-source">
              <div><strong>{{ selected.course.teacher }}</strong><span>UP 主 · {{ selected.course.account }}</span></div>
              <span>{{selected.course.video}}</span>
              <span>参考范围　{{selected.course.basis}} · {{duration(selected.course.seconds)}}</span>
              <span>练习与讲解由 CET Agent 编写</span>
              <a class="art-link" :href="selected.source" target="_blank" rel="noopener noreferrer">看 B 站原课</a>
            </div>
            <details class="method-steps" :open="!selected.workshop">
              <summary>带练步骤</summary>
              <ol><li v-for="(step,i) in selected.steps" :key="i">{{ step }}</li></ol>
            </details>
            <p v-if="selected.source && !selected.course" class="origin">来源 · {{ selected.source }}</p>
            <p v-if="selected.visibility==='public'" class="origin">开放许可 · <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">CC BY 4.0</a></p>
            <template v-if="mode==='publish'">
              <template v-if="selected.visibility!=='public'">
                <p>请核对以上内容及来源。公开分享方法、署名和已导入的配套练习。请先检查内容和来源。</p>
                <label>公开署名<input v-model="author" placeholder="请输入署名"/></label>
                <label class="consent"><input v-model="rights" type="checkbox"/><span>我确认这是我的原创方法或我有权发布，内容不含课程原文，并同意按 <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">CC BY 4.0</a> 许可他人署名使用和改编。</span></label>
                <button class="primary" :disabled="!!busy||!rights||!author.trim()" @click="change(selected,'publish')">确认公开发布</button>
              </template>
              <template v-else>
                <p>转为私有后，方法将从公开市场下架。</p>
                <button class="outline" :disabled="!!busy" @click="change(selected,'publish')">确认转为私有</button>
              </template>
            </template>
            <template v-else>
              <div class="actions">
                <span v-if="active?.id===selected.id" class="live-tag"><Icon name="check"/>全局生效中</span>
                <button v-else-if="selected.installed" class="soft" :disabled="!!busy || !!loadError" @click="chooseTeaching(selected.id)">设为全局讲解</button>
                <button v-if="selected.installed" class="primary" :disabled="!!busy" @click="practice(selected)">去带练<Icon name="arrow"/></button>
                <button :class="selected.installed?'outline':'primary'" :disabled="!!busy" @click="change(selected,'install')">{{ selected.installed?'卸载':'安装方法' }}</button>
                <button v-if="selected.mine" class="outline" :disabled="!!busy" @click="show('publish')"><Icon :name="selected.visibility==='public'?'lock':'share'"/>{{ selected.visibility==='public'?'转为私有':'发布到市场' }}</button>
              </div>
              <footer class="actions">
                <button class="ghost" @click="download(selected,false)"><Icon name="download"/>导出 JSON</button>
                <button class="ghost" @click="download(selected,true)"><Icon name="download"/>SKILL.md</button>
                <button v-if="selected.mine" class="remove" :disabled="!!busy" @click="show('remove')">删除</button>
              </footer>
            </template>
          </template>
        </template>
        <p v-else>此方法暂不可用，请刷新市场后重试。</p>
        <p v-if="error || loadError" class="warning" role="alert">{{ error || loadError }}</p>
        <p v-else-if="message" role="status">{{ message }}</p>
      </div>
    </dialog>
  </div>
</template>

<style scoped src="./skillMarket.css"></style>
