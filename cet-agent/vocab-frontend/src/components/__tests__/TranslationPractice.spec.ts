import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import TranslationView from '@/views/TranslationView.vue'
import { treeKey, clearTrees } from '@/views/translation/treeStore'
import topics from '@/views/translation/topics.json'
import papers from '@/views/translation/papers'

enableAutoUnmount(afterEach)
const render = () => mount(TranslationView, { global: { stubs: { TopNav: true, TranslationTree: true } } })
const book = () => JSON.parse(localStorage.getItem('cet:translation:1:CET-4')!)
const click = (page: ReturnType<typeof render>, name: string) =>
  page.findAll('button').find(b => b.text().includes(name))!.trigger('click')
const events: string[] = []
beforeEach(() => {
  events.length = 0
  vi.stubGlobal('fetch', vi.fn(async (url: string, init: RequestInit) => {
    if (url.endsWith('/generate')) return Response.json(topics[2])
    if (url.endsWith('/review')) return Response.json({
      summary: '表达基本准确', improved: 'Paper cutting is popular.', changes: [],
      meaning: 4, vocabulary: 2, grammar: 2, flow: 3
    })
    events.push(String(init.body))
    return Response.json({})
  }))
})
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
  localStorage.clear()
  sessionStorage.clear()
})

it('核对热词并保留收藏与首译，重译和已看过例句的练习标记为辅助', async () => {
  const page = render()
  await click(page, '收藏')
  await page.get('#tr-answer').setValue('The low–altitude economy.')
  await page.get('form.tr-compose').trigger('submit')
  expect(page.get('.tr-ok').text()).toContain('一致')
  expect(page.get('.tr-solution').text()).toContain('独立作答')
  for (let i=0; i<7; i++) {
    await click(page, '重新翻译')
    await page.get('#tr-answer').setValue('test-' + i)
    await page.get('form.tr-compose').trigger('submit')
  }
  const item = book().items['air:term:0']
  expect(item.stars).toBe(true)
  expect(item.attempts).toHaveLength(6)
  expect(item.attempts[0].answer).toBe('The low–altitude economy.')
  expect(item.attempts[1]).toMatchObject({answer:'test-2',assisted:true})
  await click(page, '逐句训练')
  await page.get('#tr-answer').setValue('My translation')
  await page.get('form.tr-compose').trigger('submit')
  expect(page.get('.tr-solution').text()).toContain('辅助')
  await flushPromises()
  expect(events.join('')).not.toMatch(/economy|My translation|test-2/)
  expect(JSON.parse(events[1]).action).toBe('review')
})

it('逐句提示与草稿跨页面保留，查看参考不算完成', async () => {
  const page = render()
  await click(page, '逐句训练')
  await click(page, '提示')
  await page.get('#tr-answer').setValue('Unfinished')
  page.unmount()
  const restored = render()
  expect((restored.get('#tr-answer').element as HTMLTextAreaElement).value).toBe('Unfinished')
  expect(restored.get('.tr-hints').text()).toContain('提示 1')
  await click(restored, '查看参考')
  expect(restored.get('.tr-index header').text()).toContain('0 / 5')
  await restored.get('.tr-compose').trigger('submit')
  expect(book().items['air:sentence:0'].attempts[0].assisted).toBe(true)
})

it('限时段落刷新后继续，到时封存且不会对空白重练显示上次的批改', async () => {
  vi.useFakeTimers()
  const page = render()
  await click(page, '段落实战')
  await click(page, '开始限时')
  await page.get('#tr-answer').setValue('Draft')
  page.unmount()
  vi.advanceTimersByTime(120000)
  const restored = render()
  expect(restored.get('.tr-clock').text()).toBe('28:00')
  expect(restored.get('.tr-nav button').attributes('disabled')).toBeDefined()
  expect(restored.find('.tr-solution').exists()).toBe(false)
  vi.setSystemTime(Date.now()+1680000)
  window.dispatchEvent(new Event('focus'))
  await nextTick()
  expect(restored.get('#tr-answer').attributes('readonly')).toBeDefined()
  expect(book().items['cet4-202512-2:passage:0'].attempts[0]).toMatchObject({timed:true,answer:'Draft'})
  await click(restored, '重新翻译')
  await click(restored, '开始限时')
  vi.setSystemTime(Date.now()+1800000)
  window.dispatchEvent(new Event('focus'))
  await nextTick()
  expect(restored.get('.tr-solution').text()).not.toContain('AI 批改')
  expect(book().items['cet4-202512-2:passage:0'].attempts).toHaveLength(1)
})

it('联网选题只发级别和去重标识，支持换题并将来源保留在生成的专题中', async () => {
  const page = render()
  expect(page.findAll('.tr-selector option')).toHaveLength(20)
  await page.get('#tr-answer').setValue('Private draft')
  const source = { title:'测试新闻', url:'https://www.chinanews.com.cn/', date:'2026-12-15', excerpt:'测试摘要' }
  const pick = (id:string) => Response.json({ topic:'传统手工艺', source:{...source,id} })
  const first = 'a'.repeat(16)
  vi.mocked(fetch).mockResolvedValueOnce(pick(first)).mockResolvedValueOnce(pick('b'.repeat(16)))
  await click(page, '搜索主题')
  await flushPromises()
  expect(page.get('.tr-news a').text()).toContain(source.date)
  await click(page,'换一个')
  await flushPromises()
  expect(JSON.parse(String(vi.mocked(fetch).mock.calls[1][1]?.body))).toEqual({level:'cet4',recent:[first]})
  await click(page,'生成专题')
  await flushPromises()
  expect(page.get('.tr-citation a').attributes('href')).toBe(source.url)
  expect(book().generated[0].source.id).toBe('b'.repeat(16))
  expect(book().items['air:term:0'].draft).toBe('Private draft')
})

it('热点检索失败不替换手填材料或当前练习', async () => {
  const page = render()
  await click(page, '自定义出题')
  await page.get('.tr-maker input').setValue('我的选题')
  vi.mocked(fetch).mockResolvedValueOnce(Response.json({detail:'新闻源暂不可用'}, {status:503}))
  await click(page,'搜索主题')
  await flushPromises()
  expect(page.get('[role=alert]').text()).toContain('新闻源暂不可用')
  expect(page.get('.tr-word').text()).toBe(topics[0].terms[0].zh)
  await click(page, '自定义出题')
  expect((page.get('.tr-maker input').element as HTMLInputElement).value).toBe('我的选题')
})

it('一次生成三种练习，共享同一篇原文，按需批改段落', async () => {
  const page = render()
  await click(page, '自定义出题')
  await page.get('.tr-maker input').setValue('剪纸艺术')
  await page.get('.tr-maker textarea').setValue('用户提供的背景')
  await page.get('.tr-maker').trigger('submit')
  await flushPromises()
  expect(page.get('.tr-word').text()).toBe(topics[2].terms[0].zh)
  await click(page, '逐句训练')
  expect(page.get('.tr-source h2').text()).toBe(topics[2].sentences[0].zh)
  await click(page, '段落实战')
  expect(page.get('.tr-source h2').text()).toBe(topics[2].sentences.map(s => s.zh).join(''))
  await page.get('#tr-answer').setValue('Paper cutting')
  await page.get('.tr-compose').trigger('submit')
  expect(page.find('.tr-feedback').exists()).toBe(false)
  await click(page, 'AI 批改')
  await flushPromises()
  expect(page.get('.tr-feedback').text()).toContain('11 / 15')
  expect(events.join('')).not.toContain('用户提供的背景')
  expect(JSON.stringify(book())).not.toContain('用户提供的背景')
})

it('分级真题保留原文，交卷后按本段打开思维树', async () => {
  const page = render()
  await click(page, '段落实战')
  const original = papers[0].sentences.map(s => s.zh).join('')
  expect(page.get('.tr-source h2').text()).toBe(original)
  expect(page.get('.tr-id').text()).toContain('四级真题')
  expect(page.findAll('.tr-selector option')).toHaveLength(topics.length + 4)
  expect(page.find('.tr-tree-action').exists()).toBe(false)
  await page.get('#tr-answer').setValue('City walks have become popular.')
  await page.get('.tr-compose').trigger('submit')
  await click(page, '用本段推演')
  expect(page.get('translation-tree-stub').attributes('source')).toBe(original)
  expect(page.get('.tr-tree').attributes('aria-pressed')).toBe('true')
  expect(window.location.hash).toBe('')
  expect(page.find('iframe').exists()).toBe(false)
  await click(page,'段落实战')
  expect(page.get('.tr-source h2').text()).toBe(original)
  expect(page.get('.tr-solution').text()).toContain('用本段推演')
  page.unmount()
  localStorage.setItem('cet-agent-level', 'CET-6')
  const six = render()
  await click(six, '段落实战')
  expect(six.get('.tr-id').text()).toContain('六级真题')
  for (const paper of papers.filter(p => p.paper.book === 'cet6')) {
    await six.get('.tr-selector select').setValue(paper.id)
    expect(six.get('.tr-source h2').text()).toBe(paper.sentences.map(s => s.zh).join(''))
  }
})

it('旧版模拟题草稿随原题号恢复，切换真题不改变已有作答', async () => {
  localStorage.setItem('cet:translation:1:CET-4', JSON.stringify({
    selected: 'air', mode: 'passage', generated: [], cursor: {},
    items: {
      'air:passage:0': { draft:'Legacy draft', hints:0, revealed:false, submitted:false, stars:false, attempts:[], deadline:0, expired:false, viewed:false }
    }
  }))
  const page = render()
  const answer = () => (page.get('#tr-answer').element as HTMLTextAreaElement).value
  expect(answer()).toBe('Legacy draft')
  expect(page.get('.tr-id').text()).toContain('内置模拟题')
  await page.get('.tr-selector select').setValue(papers[0].id)
  expect(answer()).toBe('')
  await page.get('#tr-answer').setValue('New draft')
  await page.get('.tr-selector select').setValue('air')
  expect(answer()).toBe('Legacy draft')
  page.unmount()
  expect(book().items['air:passage:0'].draft).toBe('Legacy draft')
  expect(book().items[papers[0].id + ':passage:0'].draft).toBe('New draft')
})

it('同一篇真题看过思维树，回到实战标记辅助；清除仅影响本级别', async () => {
  const source = papers[0].sentences.map(s=>s.zh).join('')
  const four = treeKey('cet4',source)
  const six = treeKey('cet6',source)
  expect(four).toBe(treeKey('cet4',source.replace('(','（').replace(')','）')+' '))
  localStorage.setItem(four+':seen','true')
  localStorage.setItem(six+':seen','true')
  const page = render()
  await click(page,'段落实战')
  await page.get('#tr-answer').setValue('An attempt after looking at the tree.')
  await page.get('form.tr-compose').trigger('submit')
  await flushPromises()
  expect(JSON.parse(events[0]).data).toMatchObject({source:'exam', assisted:true,material_id:papers[0].id})
  clearTrees('cet4')
  expect(localStorage.getItem(four+':seen')).toBeNull()
  expect(localStorage.getItem(six+':seen')).toBe('true')
})
