import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createMemoryHistory, createRouter, RouterView } from 'vue-router'
import WritingView from '@/views/WritingView.vue'
import { createDraft } from '@/components/essayBlocks/composition'

vi.mock('@/utils/audio', () => ({
  default: { stopOnlineAudio: vi.fn(), playOnlineAudio: vi.fn() },
}))

let page: VueWrapper
beforeEach(() => {
  localStorage.clear()
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} })
  vi.stubGlobal('fetch', vi.fn(async () => Response.json({ transition_check: 'local', themes: [], genres: [] })))
})
afterEach(() => {
  page?.unmount()
  localStorage.clear()
  vi.unstubAllGlobals()
})

async function open(mode: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/writing', component: WritingView }],
  })
  await router.push({ path: '/writing', query: { mode, from: 'menu' } })
  page = mount(RouterView, { global: { plugins: [router], stubs: { WritingWorkflow: true } } })
  await flushPromises()
  return router
}

async function button(label: string) {
  const control = page.findAll('button').find(b => b.text() === label)
  if (!control) throw new Error('Missing control: ' + label)
  await control.trigger('click')
  await flushPromises()
}

describe('作文页面四个入口', () => {
  it('按链接打开真实的句子升级练习，切换时保留 URL 参数和实战草稿', async () => {
    localStorage.setItem('cet-agent-writing-page', 'review')
    const router = await open('rewrite')
    expect(page.text()).toContain('循序升级')
    await button('专项练习')
    expect(page.find('[aria-label="练习难度"]').exists()).toBe(true)
    await button('语料升级站')
    expect(router.currentRoute.value.query).toEqual({ mode: 'practice', from: 'menu' })
    expect(page.find('#upgrade-original').exists()).toBe(true)
    await button('实战评审')
    await page.get('.essay-input').setValue('My previous draft.')
    await button('模板练习')
    await vi.waitFor(() => expect(page.find('.essay-studio').exists()).toBe(true))
    expect(router.currentRoute.value.query.mode).toBe('blocks')
    await button('拼出范文')
    await page.get('.studio-head .run').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query.mode).toBe('review')
    expect(page.get<HTMLTextAreaElement>('.essay-input').element.value.length).toBeGreaterThan(100)
    expect(page.text()).toContain('连接评分模型')
    await button('切换到上一份草稿')
    expect(page.get<HTMLTextAreaElement>('.essay-input').element.value).toBe('My previous draft.')
    await router.replace('/writing?mode=rewrite')
    expect(page.text()).toContain('循序升级')
  })

  it('未分级旧稿只导入选定级别，保留原稿和手写题干，按级别更新内置题干', async () => {
    const old = JSON.stringify({ index: 0, drafts: [
      createDraft(0, true),
      { ...createDraft(1, true), prompt: 'Custom prompt: write 150–200 words.' },
    ] })
    localStorage.setItem('cet-essay-blocks-v1', old)
    localStorage.setItem('cet-agent-level', 'CET-6')
    await open('blocks')
    await vi.waitFor(() => expect(page.text()).toContain('导入到六级'))
    const six = 'cet-essay-studio-v2-CET-6'
    const four = 'cet-essay-studio-v2-CET-4'
    expect(localStorage.getItem(six)).toBeNull()
    await button('CET-4')
    await button('导入到四级')
    const restored = JSON.parse(localStorage.getItem(four)!)
    expect(restored.drafts[0].prompt).toContain('120–180')
    expect(restored.drafts[0].values).toEqual(createDraft(0, true).values)
    expect(restored.drafts[1].prompt).toBe('Custom prompt: write 150–200 words.')
    expect(localStorage.getItem('cet-essay-blocks-v1')).toBe(old)
    await button('CET-6')
    expect(page.find('.legacy-import').exists()).toBe(false)
    expect(localStorage.getItem(six)).toBeNull()
    expect(page.get<HTMLTextAreaElement>('.prompt textarea').element.value).toContain('150–200')
    await button('CET-4')
    expect(page.get<HTMLTextAreaElement>('.prompt textarea').element.value).toContain('120–180')
  })
})
