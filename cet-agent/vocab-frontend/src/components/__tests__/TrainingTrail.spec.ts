import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { afterEach, expect, it, vi } from 'vitest'
import ReadingCoach from '@/views/ReadingCoach.vue'
import ReadingView from '@/views/ReadingView.vue'
import SynonymView from '@/views/SynonymView.vue'
import { trackLearning } from '@/utils/learningTrail'
import { freshMaterial } from '@/utils/trainingTarget'
import { senses } from '@/utils/senses'

vi.mock('@/utils/learningTrail', () => ({ trackLearning: vi.fn() }))
vi.mock('@/utils/sky', () => ({ mountSky: () => ({ hold: vi.fn(), destroy: vi.fn() }) }))

afterEach(() => {
  vi.unstubAllGlobals()
  vi.clearAllMocks()
  localStorage.clear()
})

async function exercise(component: typeof ReadingCoach | typeof SynonymView | typeof ReadingView, url: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:pathMatch(.*)*', component }],
  })
  await router.push(url)
  await router.isReady()
  vi.stubGlobal('matchMedia', () => ({matches: true}))
  return mount(component, { global: { plugins: [router], stubs: {
    TopNav: true, VocabTabs: true, TeachingExplanation: true, LearningModel: true, CampusScene: true,
  } } })
}

it('records only the first valid selection before guidance and keeps the hint attribution', async () => {
  const w = await exercise(ReadingCoach, '/coach?case=1')
  try {
    expect(trackLearning).not.toHaveBeenCalled()
    const advance = () => w.get('button.next').trigger('click')
    await advance()
    await advance()
    const hint = w.findAll('.actions button').find(b => b.text() === '提示')!
    await hint.trigger('click')
    await hint.trigger('click')
    await w.get('[data-token="0"]').trigger('click')
    await advance()
    await advance()
    await flushPromises()
    const calls = vi.mocked(trackLearning).mock.calls
    expect(calls.map(([, action]) => action)).toEqual(['start', 'hint', 'step'])
    expect(calls[2][3]).toMatchObject({
      activity_id: calls[0][3]?.activity_id, material_id: 1, step: 'focus', skill: 'keyword', assisted: true,
    })
  } finally { w.unmount() }
})

it('keeps an incorrect first pair distinct from the corrected synonym answer', async () => {
  const w = await exercise(SynonymView, '/synonyms?star=0&quiz=1')
  try {
    const choices = w.findAll('.answers button')
    await choices.find(b => b.text() !== senses[0].b)!.trigger('click')
    await choices.find(b => b.text() === senses[0].b)!.trigger('click')
    const calls = vi.mocked(trackLearning).mock.calls
    expect(calls.map(([, action]) => action)).toEqual(['step', 'complete'])
    expect(calls[0][3]).toMatchObject({material_id: 0, correct: false, assisted: false, step: 'pair'})
    expect(calls[1][3]).toMatchObject({correct: true, assisted: true, step: 'retry', activity_id: calls[0][3]?.activity_id})
  } finally { w.unmount() }
})

it('requires a real fresh material instead of silently substituting a previously seen one', async () => {
  const fetcher = vi.fn()
    .mockResolvedValueOnce(Response.json({material_id: 5, source: 'exam'}))
    .mockResolvedValueOnce(Response.json({material_id: null, source: 'exam'}))
  vi.stubGlobal('fetch', fetcher)
  await expect(freshMaterial('cet4', 'reading', 'careful_reading')).resolves.toMatchObject({material_id: 5})
  expect(fetcher).toHaveBeenCalledWith('/api/progress/fresh?level=cet4&module=reading&type=careful_reading')
  await expect(freshMaterial('cet6', 'listening')).rejects.toThrow('暂无符合条件')
  expect(trackLearning).not.toHaveBeenCalled()
})

it.each(['/reading?exercise=7', '/reading?fresh=1&type=careful_reading'])(
  'opens %s independently, retries with one id and flags post-reveal changes', async url => {
  const item = {
    id:7, source:'exam', level:'cet4', exercise_type:'careful_reading', title:'Reading task',
    exam_year:2024, exam_month:6, set_no:1, instruction:'Select', is_original:true,
    questions:[{id:1, q_no:46, passage_index:1, stem:'Why?', options:{A:'First',B:'Second'}}],
    content:{passages:[{label:'One',title:'Reading',text:'Some text.'}], word_bank:[]},
  }
  const submissions: Array<{id:string; assistance:string; exercise_id:number; answers:Record<string,string>}> = []
  vi.stubGlobal('fetch', vi.fn(async (url:string, init?:RequestInit) => {
    if (url.startsWith('/api/reading/catalog?')) return Response.json({years:[2025,2024]})
    if (url === '/api/progress/fresh?level=cet4&module=reading&type=careful_reading') {
      return Response.json({ material_id:7, source:'exam' })
    }
    if (url === '/api/reading/exercises/7') return Response.json(item)
    if (url.startsWith('/api/reading/exercises?')) return Response.json([item])
    if (url === '/api/reading/attempts') {
      const body = JSON.parse(String(init?.body))
      submissions.push(body)
      if (submissions.length === 1) throw new Error('lost response')
      return Response.json({id:body.id, exercise_id:7, correct:1,total:1,score:100,questions:[]})
    }
    throw new Error(url)
  }))
  const w = await exercise(ReadingView, url)
  try {
    await flushPromises()
    expect(w.get('.real-passage').text()).toContain('Some text')
    expect(trackLearning).not.toHaveBeenCalled()
    await w.get('input[value="A"]').setValue()
    const submit = async () => { await w.get('.submit-reading').trigger('click'); await flushPromises() }
    await submit()
    await submit()
    expect(submissions[0]).toMatchObject({exercise_id:7, assistance:'none', answers:{46:'A'}})
    expect(submissions[1]).toEqual(submissions[0])
    expect(w.get('.submit-reading').attributes('disabled')).toBeDefined()
    expect(trackLearning).toHaveBeenCalledWith('reading','hint','cet4',
      expect.objectContaining({step:'revealed',source:'exam',material_id:7}))
    await w.get('input[value="B"]').setValue()
    await submit()
    expect(submissions[2]).toMatchObject({exercise_id:7,assistance:'answer',answers:{46:'B'}})
    expect(submissions[2].id).not.toBe(submissions[0].id)
  } finally { w.unmount() }
})

it.each([false,true])('keeps reading answers sealed through diagnosis and safe skip (restore=%s)', async restore => {
  const item = {
    id:11, source:'ai', level:'cet4', exercise_type:'careful_reading', title:'Independent work',
    instruction:'Select', is_original:false,
    questions:[{id:1, q_no:46, passage_index:1, stem:'Why?', options:{A:'First',B:'Second'}}],
    content:{passages:[{label:'One',title:'Reading',text:'The service is exclusively for members.'}], word_bank:[]},
  }
  const attempt = {
    id:'probe-011', exercise_id:11, correct:0, total:1, score:0, revealed:false,
    questions:[{q_no:46, user_answer:'A', answer:'B', is_correct:false, explanation_zh:'SEALED_TEXT'}],
  }
  const state = {
    attempt_id:attempt.id, version:restore ? 1 : 0, stage:restore ? 'locate' : 'offered',
    q_no:46, stem:'Why?', options:{A:'First',B:'Second'}, revealed:false,
    evidence:'', observation:'',
  }
  const actions: Array<{action:string;version:number}> = []
  const submissions: unknown[] = []
  const url = '/api/reading/attempts/' + attempt.id
  let conflict = restore
  vi.stubGlobal('fetch',vi.fn(async (path:string, init?:RequestInit) => {
    if (path.startsWith('/api/reading/catalog?')) return Response.json({years:[2025]})
    if (path === '/api/reading/exercises/11') return Response.json(item)
    if (path === '/api/reading/attempts') {
      submissions.push(JSON.parse(String(init?.body)))
      return Response.json(attempt)
    }
    if (path === url) return Response.json(attempt)
    if (path === url + '/diagnosis') return Response.json(state)
    if (path === url + '/diagnosis/step') {
      const body = JSON.parse(String(init?.body))
      actions.push(body)
      state.version++
      if (conflict) {
        conflict = false
        state.stage = 'interpret'
        state.evidence = 'The service is exclusively for members.'
        return Response.json({detail:'reload'}, {status:409})
      }
      if (body.action === 'start') state.stage = 'locate'
      else if (body.action === 'locate') {
        state.stage = 'interpret'
        state.evidence = 'The service is exclusively for members.'
      } else {
        state.stage = 'completed'
        state.observation = body.action === 'skip' ? '已跳过剩余检查' : '提供依据后答对'
        state.revealed = attempt.revealed = true
      }
      return Response.json(state)
    }
    throw Error(path)
  }))
  const w = await exercise(ReadingView, '/reading?exercise=11' + (restore ? '&attempt=probe-011' : ''))
  const press = async (label:string) => {
    await w.findAll('button').find(b=>b.text()===label)!.trigger('click')
    await flushPromises()
  }
  try {
    await flushPromises()
    if (!restore) {
      const toggle = w.get<HTMLInputElement>('.diagnose-toggle input')
      expect(toggle.element.checked).toBe(false)
      await toggle.setValue(true)
      await w.get('input[value="A"]').setValue()
      await press('提交答案')
      expect(submissions).toEqual([expect.objectContaining({diagnose:true, assistance:'none'})])
      await press('开始定位原文')
    }
    expect(w.get('input[value="A"]').attributes('disabled')).toBeDefined()
    expect(w.find('.submit-reading').exists()).toBe(false)
    expect(w.find('.result-row').exists()).toBe(false)
    expect(w.text()).not.toContain('SEALED_TEXT')
    expect(trackLearning).not.toHaveBeenCalled()
    if (restore) {
      await press('跳过检查，查看解析')
      expect(w.get('blockquote').text()).toContain('exclusively')
      expect(w.text()).not.toContain('SEALED_TEXT')
      await press('跳过检查，查看解析')
      expect(actions.map(a=>a.version)).toEqual([1,2])
      expect(w.text()).toContain('已跳过剩余检查')
      expect(submissions).toHaveLength(0)
    } else {
      await press('暂时找不到')
      expect(w.get('blockquote').text()).toContain('exclusively')
      expect(w.text()).not.toContain('SEALED_TEXT')
      await w.get('input[name="probe-answer"][value="B"]').setValue()
      await press('完成检查，查看解析')
      expect(actions).toEqual([
        {version:0,action:'start'},{version:1,action:'locate',quote:''},
        {version:2,action:'interpret',answer:'B',unknown_words:[]},
      ])
      expect(w.text()).toContain('提供依据后答对')
    }
    expect(w.text()).toContain('正确答案 B')
    expect(w.text()).toContain('得分 0 / 1')
    expect(trackLearning).toHaveBeenCalledWith('reading','hint','cet4',expect.objectContaining({step:'revealed'}))
  } finally { w.unmount() }
})
