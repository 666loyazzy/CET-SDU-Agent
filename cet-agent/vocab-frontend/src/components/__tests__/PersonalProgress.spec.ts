import { afterEach, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import LearningDesk from '@/components/personal/LearningDesk.vue'
import { studyDay } from '@/components/personal/overview'
import { clearTask } from '@/utils/learningTrail'

enableAutoUnmount(afterEach)
afterEach(() => {
  vi.unstubAllGlobals()
  clearTask()
  sessionStorage.clear()
})

const settings = {
  daily_minutes: 15, target_level:'cet4', target_score:null, focus:[], exam_date:null, interests:'',
  feedback_style:'concise', personalized:true, ai_memory:false, tracking:true
}
const metric = {
  module:'reading', id:'reading', label:'阅读首答', value:'2 / 5', rate:.4, status:'limited',
  detail:'可评分的独立首答', suggestion:'先定位证据。', scope:'真题', correct:2, total:5, materials:1
}
const fact = {
  id:'read:1', at:'2026-12-03T18:00:00Z', title:'阅读第一篇', module:'reading', kind:'assisted', reason:'提交前使用提示'
}
const recommendation = {
  id:'token', module:'coach',title:'划词定位',kind:'train',path:'/coach?case=1',check:'换材料再做',
  minutes:5,evidence_ids:['read:1'],detail:'先确定证据句',reason:'最近的练习中使用了提示。'
}

async function visit(tracking=true){
  const calls: Array<{url:string,method:string,body?:any}> = []
  let current = {...settings,tracking}
  let cleared = false
  const router = createRouter({
    history:createMemoryHistory(),
    routes:['/progress','/coach'].map(path=>({path,component:{ template:'<main/>' }}))
  })
  await router.push('/progress')
  vi.stubGlobal('fetch',async(url:string,init?:RequestInit)=>{
    const body = init?.body && JSON.parse(String(init.body))
    const method = init?.method || 'GET'
    calls.push({url,method,body})
    const query = new URL(url,'http://localhost').searchParams
    if (url.includes('/overview')) return Response.json({
      level:'cet4', days:Number(query.get('days')), as_of:'t'+calls.length,
      settings:{ settings:current,version:3,source:'user' },minutes:Number(query.get('minutes') || 15),
      summary:{active_days:1,practice_count:1}, metrics:[metric],recent:cleared ? [] : [fact],
      alternatives:[{...recommendation,id:'alt',title:'交叉验证'}],
      recommendation:{...recommendation,evidence:[{...fact,id:'read:0',title:'较早的阅读记录'}]},
      followups:[],memories:[],warnings:[],plan:['回看错题']
    })
    if (url.includes('/evidence')) return Response.json({ metric, items:[fact], total:1 })
    if (url.includes('/timeline')) return Response.json({items:[fact],total:1})
    if (url.includes('/feedback')) return Response.json({ok:true,path:'/coach?case=1',run_id:'test'})
    if (url.includes('/settings')) {
      current=body
      return Response.json({settings:current,version:4,source:'user'})
    }
    if (url.includes('/trail') && method==='DELETE') cleared=true
    return Response.json({ok:true})
  })
  const page=mount(LearningDesk,{props:{level:'cet4'},global:{plugins:[router]}})
  await flushPromises()
  const press=async(word:string)=>{
    const button=page.findAll('button').find(b=>b.text().includes(word))
    expect(button,word).toBeDefined()
    await button!.trigger('click')
    await flushPromises()
  }
  return {page,press,router,calls}
}

it('uses the same 04:00 Shanghai cutoff for study records',()=>{
  expect(studyDay('2026-12-01T19:59:59Z')).toBe('2026-12-01')
  expect(studyDay('2026-12-01T20:00:00Z')).toBe('2026-12-02')
})

it('can rotate locally without sending feedback when tracking is off and shows earlier evidence',async()=>{
  const {page,press,calls}=await visit(false)
  await press('查看依据')
  expect(page.text()).toContain('较早的阅读记录')
  expect(page.text()).not.toContain('今天不方便')
  await press('临时换一个')
  expect(page.get('.lr-focus h2').text()).toBe('交叉验证')
  expect(calls.some(c=>c.url.includes('/feedback'))).toBe(false)
})

it('requests a new quiet, short suggestion and only starts a task on explicit action',async()=>{
  const {page,press,calls,router}=await visit()
  await press('5 分钟')
  await page.get('.lr-tools input').setValue(true)
  await flushPromises()
  const last=calls.filter(c=>c.url.includes('/overview')).at(-1)!
  expect(Object.fromEntries(new URL(last.url,'http://localhost').searchParams)).toMatchObject({minutes:'5',audio:'false',mic:'false'})
  expect(calls.some(c=>c.body?.action==='start')).toBe(false)
  await press('开始练习')
  expect(calls.find(c=>c.body?.action==='start')?.body).toEqual({id:'token',action:'start',level:'cet4'})
  expect(router.currentRoute.value.fullPath).toBe('/coach?case=1')
})

it('shows the reason for excluded records and filters the timeline by source',async()=>{
  const {page,press,calls}=await visit()
  await press('能力画像')
  expect(page.text()).toContain('证据有限')
  expect(page.text()).toContain('提交前使用提示')
  await press('学习轨迹')
  await page.findAll('select')[3].setValue('exam')
  await flushPromises()
  expect(calls.at(-1)!.url).toContain('source=exam')
  expect(page.text()).toContain('2026-12-03')
})

it('saves goals with a version and requires explicit confirmation to erase the trail',async()=>{
  const {page,press,calls}=await visit()
  expect(calls.some(c=>c.url.includes('/plan'))).toBe(false)
  await press('目标与记忆')
  await page.get('.lr-fields select').setValue('cet6')
  await page.get('form').trigger('submit')
  await flushPromises()
  expect(calls.find(c=>c.method==='PUT')?.body).toMatchObject({target_level:'cet6',version:3})
  await press('清除本级别')
  expect(calls.every(c=>c.method!=='DELETE')).toBe(true)
  await press('确认清除')
  expect(calls.find(c=>c.method==='DELETE')?.url).toBe('/api/progress/trail?level=cet4')
})
