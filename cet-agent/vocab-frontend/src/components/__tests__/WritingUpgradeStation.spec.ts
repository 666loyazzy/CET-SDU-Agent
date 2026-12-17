import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import WritingUpgradeStation from '@/components/WritingUpgradeStation.vue'
import { writingRewrites, type WritingLevel } from '@/content/writingRewrites'
import { localUpgrade } from '@/utils/writingUpgrade'

const props = { level: 'CET-4', model: 'test-model', modelName: 'Test', mode: 'model' } as const
const open = () => mount(WritingUpgradeStation, { props })
let page: ReturnType<typeof open>

afterEach(() => {
  page?.unmount()
  vi.unstubAllGlobals()
  localStorage.clear()
})

describe('语料升级站', () => {
  it('复用两个级别的完整例句，不把单词规则泛化到无关语境', () => {
    for (const level of Object.keys(writingRewrites) as WritingLevel[]) {
      for (const exercise of Object.values(writingRewrites[level]).flat()) {
        const result = localUpgrade(exercise.source, level, 'natural')
        expect(result.upgraded).toBeTruthy()
        expect(result.upgraded).not.toBe(exercise.source)
        expect(result.explanation).toBe(exercise.explanation)
      }
    }
    expect(localUpgrade('I get home at six.', 'CET-4', 'natural').upgraded).toBe('')
    expect(localUpgrade('They read on a daily basis.', 'CET-4', 'concise').upgraded).toBe('They read daily.')
    expect(localUpgrade('We need a lot of time.', 'CET-6', 'formal').upgraded).toBe('We need considerable time.')
  })

  it('只在点击时发送当前级别的原文，切换时丢弃迟到的结果', async () => {
    let finish!: (response: Response) => void
    const fetcher = vi.fn(() => new Promise<Response>(resolve => { finish = resolve }))
    vi.stubGlobal('fetch', fetcher)
    page = open()
    await page.get('textarea').setValue('阅读拓宽视野。')
    expect(fetcher).not.toHaveBeenCalled()
    await page.get('button.submit').trigger('click')
    expect(fetcher).toHaveBeenCalledWith('/api/writing/upgrade', expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({ text: '阅读拓宽视野。', level: 'CET-4', model: props.model, goal: 'natural' }),
    }))
    await page.setProps({ level: 'CET-6' })
    expect(page.get('textarea').element.value).toBe('')
    finish(Response.json({ upgraded: 'Reading broadens horizons.', explanation: '保留原意。', changes: [], mode: 'model' }))
    await flushPromises()
    expect(page.find('.english').exists()).toBe(false)
    await page.setProps({ level: 'CET-4' })
    expect(page.get('textarea').element.value).toBe('阅读拓宽视野。')
  })

  it('本地处理不联网，能复制结果，保留原文，不写入语料库', async () => {
    const fetcher = vi.fn()
    const writeText = vi.fn().mockResolvedValue(undefined)
    vi.stubGlobal('fetch', fetcher)
    vi.stubGlobal('navigator', { clipboard: { writeText } })
    page = open()
    await page.setProps({ mode: 'local' })
    const input = page.get('textarea')
    await input.setValue('Students get useful skills.')
    await page.get('button.submit').trigger('click')
    await page.get('button.copy').trigger('click')
    expect(writeText).toHaveBeenCalledWith('Students acquire useful skills.')
    expect(input.element.value).toBe('Students get useful skills.')
    await input.setValue('学习英语')
    await page.get('button.submit').trigger('click')
    expect(page.text()).toContain('需要 AI')
    expect(page.find('.english').exists()).toBe(false)
    expect(fetcher).not.toHaveBeenCalled()
    expect(localStorage.length).toBe(1)
  })
})
