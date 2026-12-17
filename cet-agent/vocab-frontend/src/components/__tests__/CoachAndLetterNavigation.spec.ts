import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import ReadingCoach from '@/views/ReadingCoach.vue'
import ExamLetterView from '@/views/ExamLetterView.vue'

let page: VueWrapper
async function visit(path: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:pathMatch(.*)*', component: { template: '<div />' } }],
  })
  await router.push(path)
  await router.isReady()
  page = mount(path.startsWith('/coach') ? ReadingCoach : ExamLetterView, {
    global: { plugins: [router] },
  })
  return router
}

async function finishTimedCase() {
  vi.useFakeTimers({ toFake: ['Date', 'setInterval', 'clearInterval'] })
  await page.get('select[aria-label="模式"]').setValue('exam')
  await page.get('select[aria-label="单题训练时间"]').setValue('30')
  await page.get('aside .next').trigger('click')
  await vi.advanceTimersByTimeAsync(31_000)
  expect(page.get('aside h2').text()).toContain('时间到')
}

afterEach(() => {
  page?.unmount()
  vi.useRealTimers()
  vi.unstubAllGlobals()
  localStorage.removeItem('cet-agent-level')
})

describe('reading coach navigation', () => {
  it('restarts the only CET-4 case, and previews CET-6 only by explicit choice', async () => {
    localStorage.setItem('cet-agent-level', 'CET-4')
    const router = await visit('/coach')
    expect(page.findAll('[aria-label="切换真题"] option')).toHaveLength(1)
    await finishTimedCase()
    expect(page.get('.actions .next').text()).toBe('再练本题')
    expect(page.get('.actions a').attributes('href')).toContain('/synonyms?star=')
    await page.get('.actions .next').trigger('click')
    expect(page.get('aside .next').text()).toBe('开始计时')
    await page.get('.level-preview').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query.case).toBe('1')
    expect(page.get('.coach-heading').text()).toContain('跨级试练')
    expect(localStorage.getItem('cet-agent-level')).toBe('CET-4')
    await page.get('.level-preview').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.query.case).toBe('0')
  })

  it('wraps the last CET-6 case to a CET-6 question, keeping link parameters', async () => {
    localStorage.setItem('cet-agent-level', 'CET-6')
    const router = await visit('/coach?case=3&from=star#review')
    expect(page.get('footer').text()).toContain('5 / 5')
    await finishTimedCase()
    await page.get('.actions .next').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe('/coach?case=1&from=star#review')
    expect(page.get('footer').text()).toContain('1 / 5')
    await page.get('.cet-level-btn').trigger('click')
    await flushPromises()
    expect(page.get('footer').text()).toContain('1 / 1')
  })
})

it('limits exam letter returns to the progress and typing pages', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false })))
  const router = await visit('/exam-letter?from=progress')
  expect(page.get('.toolbar a').attributes('href')).toBe('/progress')
  await router.replace('/exam-letter')
  expect(page.get('.toolbar a').attributes('href')).toBe('/typing')
  await router.replace('/exam-letter?from=https://example.org')
  expect(page.get('.toolbar a').attributes('href')).toBe('/typing')
})
