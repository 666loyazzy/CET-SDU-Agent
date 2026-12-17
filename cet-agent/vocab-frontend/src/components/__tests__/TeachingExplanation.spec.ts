import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import TeachingExplanation from '@/components/TeachingExplanation.vue'
import { applyTeachingCatalog, refreshTeaching, teaching } from '@/composables/teaching'
import type { Skill, SkillMarket } from '@/views/skillMarketData'

const methods: Skill[] = ['style-socratic', 'style-exam', 'style-guided', 'lesson'].map(id => ({
  id, title: id, summary: '定位证据', steps: ['先划词', '再看原文'], source: '', author: '',
  category: '阅读', installed: true, visibility: 'private', mine: true, version: '1', installs: 1,
}))
const catalog = (active_id: string | null): SkillMarket => ({ active_id, skills: methods, jobs: [] })
const props = { question: '哪些词是线索？', text: '找限定词。再看同义表达。' }
const open = () => mount(TeachingExplanation, {props})
afterEach(() => {
  vi.unstubAllGlobals()
  applyTeachingCatalog({ active_id: null, skills: [], jobs: [] })
})

describe('全局讲解', () => {
  it('默认保留原文，切换后重置展开状态并同步其他讲解', async () => {
    applyTeachingCatalog(catalog(null))
    const first = open()
    const second = open()
    expect(first.text()).toBe(props.text)
    applyTeachingCatalog(catalog('style-socratic'))
    await flushPromises()
    expect(first.text()).toContain(props.question)
    expect(first.text()).not.toContain(props.text)
    await first.get('button').trigger('click')
    expect(first.text()).toContain(props.text)
    expect(second.text()).not.toContain(props.text)
    const save = vi.fn().mockResolvedValue(Response.json({active_id:'style-exam'}))
    vi.stubGlobal('fetch', save)
    await first.get('select').setValue('style-exam')
    await flushPromises()
    expect(save).toHaveBeenCalledWith('/api/skills/active', expect.objectContaining({
      method:'POST', body:JSON.stringify({skill_id:'style-exam'}),
    }))
    for (const page of [first, second]) {
      expect(page.text()).toContain('找限定词。')
      expect(page.text()).not.toContain('再看同义表达。')
      page.unmount()
    }
  })

  it('逐步讲解按句展开，私人方法逐步带练并保留原解析', async () => {
    applyTeachingCatalog(catalog('style-guided'))
    const page = open()
    expect(page.text()).not.toContain('再看同义表达。')
    await page.get('button').trigger('click')
    expect(page.text()).toContain('再看同义表达。')
    applyTeachingCatalog(catalog('lesson'))
    await flushPromises()
    expect(page.text()).toContain('先划词')
    await page.get('button').trigger('click')
    expect(page.text()).toContain('再看原文')
    await page.findAll('button').at(-1)!.trigger('click')
    expect(page.text()).toContain(props.text)
    applyTeachingCatalog({ ...catalog('lesson'), skills: methods.map(s => ({ ...s, installed:false })) })
    await flushPromises()
    expect(page.text()).toBe(props.text)
    page.unmount()
  })

  it('返回迟到的旧请求不得覆盖市场里更新的选择', async () => {
    let finish!: (value:Response) => void
    vi.stubGlobal('fetch', () => new Promise<Response>(resolve => {finish=resolve}))
    const pending = refreshTeaching()
    applyTeachingCatalog(catalog('style-guided'))
    finish(Response.json(catalog('style-exam')))
    await pending
    expect(teaching.activeId).toBe('style-guided')
  })
})
