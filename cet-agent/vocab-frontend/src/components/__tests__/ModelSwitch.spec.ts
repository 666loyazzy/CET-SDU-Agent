import { afterEach, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import PronunciationCoach from '@/components/PronunciationCoach.vue'
import WritingView from '@/views/WritingView.vue'

enableAutoUnmount(afterEach)
afterEach(() => {
  vi.unstubAllGlobals()
  localStorage.clear()
})

const deepseek = {
  default: 'deepseek-flash',
  models: [{ id: 'deepseek-flash', name: 'Flash' }, { id: 'deepseek-v4-pro', name: 'Pro' }],
  transition_check: 'model',
}
const custom = {
  default: 'provider/custom',
  models: [{ id: 'provider/custom', name: '当前配置' }],
  transition_check: 'model',
}
const saved = () => window.dispatchEvent(new Event('cet-models-updated'))

it('作文根据系统配置选择默认模型，刷新时保留题目和正文，后续评审使用新模型', async () => {
  localStorage.setItem('cet-agent-writing-page', 'review')
  localStorage.setItem('cet-agent-writing-model', 'deepseek-v4-pro')
  let catalog = deepseek
  const requests: unknown[] = []
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    if (url === '/api/writing/models') return Response.json(catalog)
    if (url === '/api/writing/review-stream') {
      requests.push(JSON.parse(String(init?.body)))
      return new Response('event: done\ndata: {}\n\n')
    }
    return Response.json({ themes: [], genres: [] })
  })
  const page = mount(WritingView, { global: { stubs: { TopNav: true, WritingWorkflow: true } } })
  await flushPromises()
  const select = page.get<HTMLSelectElement>('select[aria-label="评审模型"]')
  expect(select.element.value).toBe('deepseek-flash')
  await select.setValue('deepseek-v4-pro')
  await page.get('#writing-topic').setValue('Topic')
  await page.get('#writing-essay').setValue('My draft.')
  catalog = custom
  saved()
  await flushPromises()
  expect(select.element.value).toBe('provider/custom')
  expect(select.text()).toBe('当前配置')
  await page.findAll('button').find(button => button.text() === '开始评审')!.trigger('click')
  await flushPromises()
  expect(requests).toEqual([expect.objectContaining({ model: 'provider/custom', topic: 'Topic', essay: 'My draft.' })])
})

it('发音讲解支持通道内切换，配置刷新不丢提问，不能让旧请求覆盖最新配置', async () => {
  localStorage.setItem('cet-agent-speaking-model', 'deepseek-v4-pro')
  const requests: unknown[] = []
  let finish!: (response: Response) => void
  const pending = new Promise<Response>(resolve => { finish = resolve })
  let calls = 0
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    if (url === '/api/pronunciation/models') {
      calls++
      if (calls === 2) return pending
      return Response.json(calls === 1 ? deepseek : custom)
    }
    if (url === '/api/pronunciation/coach-stream') {
      requests.push(JSON.parse(String(init?.body)))
      return new Response('event: result\ndata: {"conversation_id":"one","answer":"建议"}\n\n')
    }
    return Response.json([])
  })
  const page = mount(PronunciationCoach, { props: { exerciseId: 'example' }, global: { stubs: { AgentWorkflow: true } } })
  await flushPromises()
  const select = page.get<HTMLSelectElement>('select[aria-label="教学模型"]')
  expect(select.element.value).toBe('deepseek-flash')
  expect(select.findAll('option')).toHaveLength(2)
  await select.setValue('deepseek-v4-pro')
  await page.get('form').trigger('submit')
  await flushPromises()
  expect(requests[0]).toMatchObject({ model: 'deepseek-v4-pro' })
  await page.get('input').setValue('下一步练什么？')
  saved()
  saved()
  await flushPromises()
  finish(Response.json(deepseek))
  await flushPromises()
  expect(select.element.value).toBe('provider/custom')
  expect(select.text()).toBe('当前配置')
  await page.get('form').trigger('submit')
  await flushPromises()
  expect(requests[1]).toMatchObject({ model: 'provider/custom', question: '下一步练什么？' })
  page.unmount()
  saved()
  expect(calls).toBe(3)
})

it('模型列表不可用时不携带旧模型覆盖服务端配置', async () => {
  localStorage.setItem('cet-agent-speaking-model', 'deepseek-v4-pro')
  const requests: unknown[] = []
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    if (url === '/api/pronunciation/models') return Response.json({}, { status: 503 })
    if (url === '/api/pronunciation/coach-stream') {
      requests.push(JSON.parse(String(init?.body)))
      return new Response('event: result\ndata: {"conversation_id":"two","answer":"反馈"}\n\n')
    }
    return Response.json([])
  })
  const page = mount(PronunciationCoach, {
    props: { exerciseId: 'example', practiceId: 'test', autoFeedback: true },
    global: { stubs: { AgentWorkflow: true } },
  })
  await flushPromises()
  expect(requests).toHaveLength(1)
  expect(requests[0]).not.toHaveProperty('model')
  expect(page.get('select[aria-label="教学模型"]').text()).toBe('跟随系统设置')
})
