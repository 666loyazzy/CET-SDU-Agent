import { createMemoryHistory, createRouter } from 'vue-router'
import { afterEach, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { applyTeachingCatalog } from '@/composables/teaching'
import { motionAllowed, toggleMotion } from '@/composables/studyMotion'
import { studyDay } from '@/components/personal/overview'
import ChatView from '@/views/ChatView.vue'
import RhineLoop from '@/components/RhineLoop.vue'
import MethodClock from '@/components/MethodClock.vue'
import type { Skill, SkillMarket } from '@/views/skillMarketData'

enableAutoUnmount(afterEach)
afterEach(() => {
  vi.unstubAllGlobals()
  if (!motionAllowed.value) toggleMotion()
  applyTeachingCatalog({ active_id: null, skills: [], jobs: [] })
  localStorage.clear()
  sessionStorage.clear()
})

const skills: Skill[] = ['first', 'second'].map(id => ({
  id, title: id, category: '阅读', summary: '题干定位', steps: ['划词', '定位'],
  source: '', author: '', version: '1', mine: true, installed: true, installs: 1, visibility: 'private',
}))

function response(meta: object, text = 'answer') {
  return 'event: meta\ndata: ' + JSON.stringify(meta) + '\n\nevent: delta\ndata: ' + JSON.stringify({ text }) + '\n\n'
}

async function visit(path = '/', responses: (string | Promise<string>)[] = [], snapshot?:object) {
  const catalog: SkillMarket = { active_id: null, skills, jobs: [] }
  const requests: {skill_id: string | null, mode: string | null, messages: {role: string, content: string}[]}[] = []
  const trail: unknown[] = []
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    if (snapshot && url.includes('/progress/overview')) return Response.json(snapshot)
    if (url === '/api/progress/events') {
      trail.push(JSON.parse(String(init?.body)))
      return Response.json({ stored: true })
    }
    if (url === '/api/skills') return Response.json(catalog)
    if (url === '/api/skills/active') {
      catalog.active_id = JSON.parse(String(init?.body)).skill_id
      return Response.json({ active_id: catalog.active_id })
    }
    if (url !== '/api/chat') throw Error(url)
    requests.push(JSON.parse(String(init?.body)))
    return new Response(await responses.shift() ?? 'event: delta\ndata: {"text":"answer"}\n\n')
  })
  const router = createRouter({ history: createMemoryHistory(), routes: [
    { path: '/', alias: '/chat', component: ChatView }, { path: '/:rest(.*)*', component: {template: '<div/>'} },
  ] })
  await router.push(path)
  applyTeachingCatalog(catalog)
  const page = mount(ChatView, {global:{plugins:[router], stubs:{LearningModel:true}}})
  async function submit(text: string) {
    await page.get('textarea').setValue(text)
    await page.get('form').trigger('submit')
    await flushPromises()
  }
  return { page, router, requests, submit, catalog, trail }
}

it('首页显示本次预算，切换任务不启动练习，周计划读取长期时间', async () => {
  const task = { id:'one', title:'检查句子', minutes:10, kind:'train',module:'translation',reason:'多次漏译' }
  const {page,requests}=await visit('/',[],{
    level:'cet4', minutes:15, settings:{settings:{daily_minutes:55,personalized:true,tracking:false}},
    summary:{due_words:8}, metrics:[], recommendation:task, plan:['练习 10 分钟'],
    alternatives:[{...task,id:'two',title:'逐词核对'}]
  })
  await flushPromises()
  expect(page.get('.ht-budget').text()).toContain('15 分钟')
  expect(page.get('.ht-reason').text()).toBe('多次漏译')
  await page.get('.ht-controls .ht-alt').trigger('click')
  expect(page.get('.ht-focus strong').text()).toBe('逐词核对')
  await page.get('.ht-footer button').trigger('click')
  expect(page.get('.ht-plan').text()).toContain('练习 10 分钟')
  await page.get('.study-plan').trigger('click')
  await flushPromises()
  expect((page.get('textarea').element as HTMLTextAreaElement).value).toContain('每天有 55 分钟')
  expect(requests).toHaveLength(0)
})

it('首页预填系统、轨迹与画像问题，并保留独立翻译练习与游戏入口', async () => {
  const { page, requests } = await visit()
  expect(page.get('h1').text()).toContain('首页')
  const quick = page.findAll('.practice-entry').map(item => item.attributes('href'))
  expect(quick).toContain('/translation')
  expect(quick).toContain('/games')
  const buttons = page.findAll('.suggestions button')
  expect(buttons.map(item => item.text())).toEqual(['系统怎么用', '我的学习轨迹', '分析能力画像'])
  await buttons[1].trigger('click')
  expect(page.get<HTMLTextAreaElement>('textarea').element.value).toContain('学习轨迹')
  expect(requests).toHaveLength(0)
})

it('只有训练计入轨迹，每轮重新判断话题，个人问题与回答成对标记且不重复提交链接', async () => {
  sessionStorage.setItem('cet-session-constraints-cet4', JSON.stringify({
    day: studyDay(Date.now()), minutes: 17, audio: false, mic: true,
  }))
  const { page, submit, requests, trail } = await visit('/', [
    response({ mode: 'reading' }),
    response({ mode: 'guide' }),
    response({ mode: 'personal', local_only: true, links: [{ title: '能力画像', path: '/progress?tab=profile' }] }, '个人摘要'),
    response({ mode: 'general' }),
  ])
  await submit('出一道阅读题')
  await submit('系统怎么用')
  await submit('我的弱项有哪些？')
  expect(page.get('.mode-chip').text()).toBe('个人学习记录')
  await submit('介绍一下太阳系')
  expect(requests.map(item => item.mode)).toEqual([null, null, null, null])
  expect(requests[3]).toMatchObject({ minutes: 17, audio: false, mic: false })
  expect(requests[3].messages.slice(-3)).toEqual([
    { role: 'user', content: '我的弱项有哪些？', local_only: true },
    { role: 'assistant', content: '个人摘要', local_only: true },
    { role: 'user', content: '介绍一下太阳系' },
  ])
  expect(page.get('.mode-chip').text()).toBe('自由对话')
  expect(page.findAll('.reply-links a').map(link => link.attributes('href'))).toEqual(['/progress?tab=profile'])
  expect(trail).toHaveLength(1)
})

it('仅从站内目录创建跳转，回答中的 HTML、图片及链接均不能执行操作', async () => {
  const links = ['/progress?tab=history', '//example.org', '/?ask=submit', '/games?ask=test', '/unknown', '/progress?tab=history']
    .map(path => ({ title: '查看记录', path }))
  const markdown = '**说明** [链接](javascript:alert(1)) ![图](https://example.org/a)\n\n<img src=x onerror=alert(1)><iframe src="x"></iframe><b onclick=alert(1)>保留文字</b>'
  const { page, submit } = await visit('/', [response({ mode: 'guide', links }, markdown)])
  await submit('如何查看我的学习记录？')
  const bubble = page.get('.row.assistant .bubble')
  expect(bubble.get('strong').text()).toBe('说明')
  expect(bubble.text()).toContain('保留文字')
  expect(bubble.find('script,img,iframe,[onclick],[onerror]').exists()).toBe(false)
  expect(bubble.findAll('a').map(link => link.attributes('href'))).toEqual(['/progress?tab=history'])
})

it('自由对话临时跳出全局方法，原草稿和全局选择不变', async () => {
  const { page, router, requests, submit, catalog } = await visit()
  catalog.active_id = 'first'
  applyTeachingCatalog(catalog)
  await flushPromises()
  await page.get('textarea').setValue('方法草稿')
  await page.get('.sub-header a[href="/?assistant=1"]').trigger('click')
  await flushPromises()
  await submit('自由提问')
  expect(requests[0].skill_id).toBeNull()
  expect(catalog.active_id).toBe('first')
  await router.push('/')
  await flushPromises()
  expect(page.get<HTMLTextAreaElement>('textarea').element.value).toBe('方法草稿')
})

it('返回首页保留对话和草稿，继续对话与从首页发送都恢复上下文，清空才移除历史', async () => {
  const { page, requests, submit, router } = await visit('/chat')
  const input = page.get<HTMLTextAreaElement>('textarea')
  await submit('上个问题')
  await input.setValue('未发送的草稿')
  expect(page.get('.chat-switch').text()).toBe('返回首页')
  await page.get('.chat-switch').trigger('click')
  await flushPromises()
  expect(router.currentRoute.value.path).toBe('/')
  expect(page.get('.chat-switch').text()).toBe('继续对话')
  expect(page.find('.chat-start').exists()).toBe(true)
  expect(page.find('.row').exists()).toBe(false)
  expect(input.element.value).toBe('未发送的草稿')
  await page.get('.chat-switch').trigger('click')
  expect(page.get('.row.user').text()).toBe('上个问题')
  expect(input.element.value).toBe('未发送的草稿')
  await page.get('.cet-nav-link.active').trigger('click')
  await flushPromises()
  expect(page.find('.chat-start').exists()).toBe(true)
  await page.get('form').trigger('submit')
  await flushPromises()
  expect(requests[1].messages.map(item => item.content)).toEqual(['上个问题', 'answer', '未发送的草稿'])
  expect(page.findAll('.row.user')).toHaveLength(2)
  await page.get('.controls .reset-btn').trigger('click')
  expect(page.find('.chat-switch').exists()).toBe(false)
  expect(page.find('.chat-start').exists()).toBe(true)
})

it('返回首页后后台回复不强制展开，级别间独立且可以恢复已完成的回答', async () => {
  let finish!: (value: string) => void
  const late = new Promise<string>(resolve => { finish = resolve })
  const { page, submit } = await visit('/', [late])
  await submit('四级提问')
  expect(page.get<HTMLTextAreaElement>('textarea').element.disabled).toBe(true)
  await page.get('.cet-brand').trigger('click')
  expect(page.find('.chat-start').exists()).toBe(true)
  finish(response({ mode: 'general' }, '四级的回答'))
  await flushPromises()
  expect(page.find('.row').exists()).toBe(false)
  expect(page.get<HTMLTextAreaElement>('textarea').element.disabled).toBe(false)
  const levels = page.findAll('.cet-level button')
  await levels[1].trigger('click')
  await flushPromises()
  expect(page.find('.chat-switch').exists()).toBe(false)
  await submit('六级提问')
  await levels[0].trigger('click')
  await flushPromises()
  expect(page.get('.chat-switch').text()).toBe('继续对话')
  await page.get('.chat-switch').trigger('click')
  expect(page.get('.row.assistant').text()).toBe('四级的回答')
  expect(page.text()).not.toContain('六级提问')
})

it('从临时带练和翻译返回首页，继续时恢复各自的路由和草稿，全局选择不变', async () => {
  const { page, router, catalog, submit } = await visit()
  catalog.active_id = 'first'
  applyTeachingCatalog(catalog)
  await flushPromises()
  await submit('全局讲解')
  await page.get('.chat-switch').trigger('click')
  expect(page.find('.chat-start').exists()).toBe(true)
  await page.get('.chat-switch').trigger('click')
  expect(page.get('.row.user').text()).toBe('全局讲解')
  for (const path of ['/?skill=first', '/?assistant=1&practice=translation']) {
    await router.push(path)
    await flushPromises()
    await submit('专项 ' + path)
    await page.get('textarea').setValue('草稿 ' + path)
    await page.get('.cet-nav-link.active').trigger('click')
    await flushPromises()
    expect(page.get('.chat-switch').text()).toBe('继续对话')
    expect(page.find('.chat-start').exists()).toBe(true)
    expect(page.find('.row').exists()).toBe(false)
    expect(router.currentRoute.value.query).toEqual(path.includes('assistant') ? { assistant: '1' } : {})
    await page.get('.chat-switch').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual(router.resolve(path).query)
    expect(page.get('.row.user').text()).toBe('专项 ' + path)
    expect(page.get<HTMLTextAreaElement>('textarea').element.value).toBe('草稿 ' + path)
  }
  await router.push('/')
  await flushPromises()
  expect(page.get('.row.user').text()).toBe('全局讲解')
  expect(catalog.active_id).toBe('first')
})

it('直接进入翻译仅预填邀请，收到有效回复后只记录参与', async () => {
  const { page, requests, submit, trail } = await visit('/?practice=translation&ask=unexpected')
  await flushPromises()
  const invitation = page.get<HTMLTextAreaElement>('textarea').element.value
  expect(invitation).toContain('汉译英练习')
  expect(requests).toHaveLength(0)
  expect(trail).toHaveLength(0)
  expect(page.text()).toContain('不计入考试评分')
  await submit(invitation)
  expect(requests[0]).toMatchObject({ skill_id: null, mode: 'translation' })
  expect(trail).toEqual([expect.objectContaining({
    action: 'complete', module: 'translation', level: 'cet4', data: { mode: 'dialogue' },
  })])
  expect(JSON.stringify(trail)).not.toContain(invitation)
})

it('翻译对话独立保留草稿及消息，退出后恢复原有讲解与普通草稿', async () => {
  const { page, router, requests, submit, catalog, trail } = await visit()
  const field = page.get<HTMLTextAreaElement>('textarea')
  await field.setValue('普通草稿')
  catalog.active_id = 'first'
  applyTeachingCatalog(catalog)
  await flushPromises()
  await field.setValue('讲解草稿')
  await router.push('/?practice=translation')
  await flushPromises()
  expect(field.element.value).toContain('汉译英')
  await submit('请给我一道翻译题')
  expect(requests[0].skill_id).toBeNull()
  await field.setValue('练习草稿')
  await router.push('/')
  await flushPromises()
  expect(field.element.value).toBe('讲解草稿')
  expect(page.text()).not.toContain('请给我一道翻译题')
  await submit('讲解提问')
  expect(requests[1].skill_id).toBe('first')
  expect(trail[1]).toMatchObject({ module: 'chat', data: { mode: 'guided' } })
  await router.push('/?practice=translation')
  await flushPromises()
  expect(field.element.value).toBe('练习草稿')
  expect(page.text()).toContain('请给我一道翻译题')
  catalog.active_id = null
  applyTeachingCatalog(catalog)
  await router.push('/')
  await flushPromises()
  expect(field.element.value).toBe('普通草稿')
})

it('普通、全局讲解、相同方法的临时带练和其他方法分别保存对话，退出后恢复原会话', async () => {
  const { page, router, requests, submit, catalog } = await visit()
  await submit('普通提问')
  catalog.active_id = 'first'
  applyTeachingCatalog(catalog)
  await flushPromises()
  await submit('全局提问')
  await page.get('textarea').setValue('全局草稿')
  for (const skill of ['first', 'second']) {
    await router.push({path: '/', query: {skill}})
    await flushPromises()
    expect(page.get<HTMLTextAreaElement>('textarea').element.value).toBe('')
    await submit('本次提问 ' + skill)
  }
  expect(requests.map(r => r.skill_id)).toEqual([null, 'first', 'first', 'second'])
  expect(requests.map(r => r.messages.length)).toEqual([1, 1, 1, 1])
  await page.get('.method-plan header button').trigger('click')
  await flushPromises()
  expect(page.get<HTMLTextAreaElement>('textarea').element.value).toBe('全局草稿')
  expect(page.text()).toContain('全局提问')
  expect(page.text()).not.toContain('本次提问')
  await page.findAll('button').find(b => b.text() === '恢复默认讲解')!.trigger('click')
  await flushPromises()
  expect(page.text()).toContain('普通提问')
  await submit('普通追问')
  expect(requests.at(-1)?.messages.map(m => m.content)).toEqual(['普通提问', 'answer', '普通追问'])
})

it('未安装的方法不回退到其他对话，普通空闲首页支持关闭动效', async () => {
  const { page, router, requests } = await visit()
  expect(page.find('.tide-scene').exists()).toBe(true)
  toggleMotion()
  await flushPromises()
  expect(page.find('.tide-scene').exists()).toBe(false)
  toggleMotion()
  await router.push('/?skill=removed')
  await flushPromises()
  expect(page.find('.tide-scene').exists()).toBe(false)
  expect(page.text()).toContain('未安装')
  expect(page.get<HTMLTextAreaElement>('textarea').element.disabled).toBe(true)
  await page.get('form').trigger('submit')
  expect(requests).toHaveLength(0)
})

it('输入、保留草稿和对话期间停下无穷环，清空后恢复空闲动画', async () => {
  const { page, submit } = await visit()
  const field = page.get('textarea')
  const running = () => page.getComponent(RhineLoop).props('running')
  expect(running()).toBe(true)
  await field.trigger('focus')
  expect(running()).toBe(false)
  await field.setValue('复习计划')
  await field.trigger('blur')
  expect(running()).toBe(false)
  await field.setValue('')
  expect(running()).toBe(true)
  await submit('复习计划')
  expect(running()).toBe(false)
  expect(page.find('.chat-watermark').exists()).toBe(true)
  await page.get('.controls .reset-btn').trigger('click')
  expect(running()).toBe(true)
})

it('计时器仅向第一次打开的级别迁移旧记录，切换后独立保存时长', async () => {
  const key = 'cet-method-clock:first'
  sessionStorage.setItem(key, JSON.stringify({minutes:5,elapsed:1000}))
  const clock = mount(MethodClock, {props:{methodId:'first',level:'CET-6'}})
  expect(clock.get('[role=timer]').text()).toContain('04:59')
  await clock.setProps({level:'CET-4'})
  expect(clock.get('[role=timer]').text()).toBe('00:00')
  await clock.get('select').setValue('3')
  await clock.setProps({level:'CET-6'})
  expect(clock.get('[role=timer]').text()).toContain('04:59')
  await clock.setProps({level:'CET-4'})
  expect(clock.get('[role=timer]').text()).toContain('03:00')
})
