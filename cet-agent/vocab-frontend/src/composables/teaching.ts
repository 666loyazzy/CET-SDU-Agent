import { computed, reactive } from 'vue'
import { request, type Skill, type SkillMarket } from '@/views/skillMarketData'

export const teaching = reactive({
  methods: [] as Skill[],
  activeId: null as string | null,
  failed: false,
  busy: false,
})
export const activeMethod = computed(() => teaching.methods.find(item => item.id === teaching.activeId))
let loading: Promise<void> | undefined
let revision = 0

export function applyTeachingCatalog(data: SkillMarket) {
  revision++
  loading = undefined
  teaching.methods = data.skills.filter(item => item.installed)
  teaching.activeId = data.active_id ?? null
  teaching.failed = false
}

export function refreshTeaching() {
  if (loading) return loading
  const seq = ++revision
  loading = request<SkillMarket>().then(data => {
    if (seq !== revision) return
    applyTeachingCatalog(data)
  }).catch(() => {
    if (seq !== revision) return
    teaching.activeId = null
    teaching.methods = []
    teaching.failed = true
  }).finally(() => {
    if (seq === revision) loading = undefined
  })
  return loading
}

export function syncTeaching() {
  loading = undefined
  void refreshTeaching()
}

export async function setTeaching(id: string | null) {
  if (teaching.busy) return
  teaching.busy = true
  try {
    const result = await request<{active_id:string|null}>('/active', { skill_id: id })
    revision++
    loading = undefined
    teaching.activeId = result.active_id
    teaching.failed = false
    window.dispatchEvent(new Event('cet-teaching-changed'))
  } catch {
    teaching.failed = true
  } finally {
    teaching.busy = false
  }
}
