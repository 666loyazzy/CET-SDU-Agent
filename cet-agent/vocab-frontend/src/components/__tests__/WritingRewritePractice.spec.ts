import { mount, flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, ref } from 'vue'
import TopNav from '@/components/TopNav.vue'
import WritingRewritePractice from '@/components/WritingRewritePractice.vue'
import { currentLevel } from '@/composables/vocabSession'
import { writingRewrites, type WritingLevel } from '@/content/writingRewrites'
import { guidedRewrites } from '@/content/writingRewrites/guided'
import { checkRewrite, rewrittenSentence } from '@/utils/writingRewrite'
import audioManager from '@/utils/audio'

vi.mock('@/utils/audio', () => ({
  default: {
    playOnlineAudio: vi.fn().mockResolvedValue(new EventTarget()),
    stopOnlineAudio: vi.fn(),
  },
}))

const PracticeHost = defineComponent({
  setup() {
    const level = ref(currentLevel())
    return () => h('div', [
      h(TopNav, {
        active: 'writing',
        onLevelChange: (next: WritingLevel) => { level.value = next },
      }),
      h(WritingRewritePractice, { level: level.value }),
    ])
  },
})

const openPage = () => mount(PracticeHost, { attachTo: document.body })
const pages: ReturnType<typeof openPage>[] = []
async function visit(mode?: '专项练习' | '循序升级') {
  const page = openPage()
  pages.push(page)
  await flushPromises()
  const button = (label: string) => {
    const match = page.findAll('button').find(item => item.text() === label)
    if (!match) throw Error(`Missing button ${label}`)
    return match
  }
  if (mode) await button(mode).trigger('click')
  const level = (book: WritingLevel) => button(book).trigger('click')
  const difficulty = (name: string) => page.findAll('[aria-label="练习难度"] button')
    .find(item => item.text().startsWith(name))!.trigger('click')
  const source = () => page.get('#rewrite-source').text()
  return { page, button, level, difficulty, source }
}

beforeEach(() => {
  localStorage.clear()
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')))
})
afterEach(() => {
  while (pages.length) pages.pop()!.unmount()
  vi.unstubAllGlobals()
  vi.clearAllMocks()
})

describe('writing rewrite curriculum', () => {
  it('contains forty distinct prompts in each of the six sets with viable answers and hints', () => {
    const seen = new Set<string>()
    for (const book of Object.values(writingRewrites)) {
      for (const [difficulty, exercises] of Object.entries(book)) {
        expect(exercises).toHaveLength(40)
        for (const exercise of exercises) {
          const key = exercise.source.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim()
          expect(seen.has(key), exercise.source).toBe(false)
          seen.add(key)
          expect(exercise.meaning).toMatch(/[\u3400-\u9fff]/)
          expect(exercise.explanation).toMatch(/[\u3400-\u9fff]/)
          expect(exercise.source).not.toMatch(/[\[\]\u3400-\u9fff]/)
          expect(Boolean(exercise.target)).toBe(difficulty !== 'structure')
          expect(Boolean(exercise.hint)).toBe(difficulty !== 'word')
          expect(checkRewrite(exercise, exercise.source)).toBe('unchanged')
          const target = exercise.target
          if (target) expect(target.before + target.original + target.after).toBe(exercise.source)
          for (const answer of exercise.answers) {
            if (difficulty === 'word') expect(answer).toMatch(/^[a-z]+(?:-[a-z]+)*$/i)
            if (difficulty === 'phrase') expect(answer.trim().split(/\s+/).length).toBeGreaterThan(1)
            if (difficulty === 'structure') expect(answer).toMatch(/[.!?]$/)
            expect(checkRewrite(exercise, answer)).toBe('matched')
            expect(checkRewrite(exercise, rewrittenSentence(exercise, answer))).toBe('matched')
          }
        }
      }
    }
    expect(seen.size).toBe(240)
  })

  it('uses short base sentences and builds each step from the previous reference', () => {
    for (const lessons of Object.values(guidedRewrites)) {
      expect(lessons.length).toBeGreaterThan(3)
      expect(new Set(lessons.map(lesson => lesson.id)).size).toBe(lessons.length)
      for (const { steps: [word, detail, structure] } of lessons) {
        expect(word.source.split(/\s+/).length).toBeLessThanOrEqual(7)
        expect(rewrittenSentence(word)).toBe(detail.source)
        expect(rewrittenSentence(detail)).toBe(structure.source)
        expect(structure.source.split(/\s+/).length).toBeLessThanOrEqual(14)
        for (const exercise of [word, detail, structure]) {
          expect(checkRewrite(exercise, exercise.source)).toBe('unchanged')
          for (const answer of exercise.answers) {
            expect(checkRewrite(exercise, answer)).toBe('matched')
            expect(checkRewrite(exercise, rewrittenSentence(exercise, answer))).toBe('matched')
          }
        }
      }
    }
  })
})

describe('writing practice from the composition page', () => {
  it('starts with a short guided prompt, continues within the same example, and compares the whole progression', async () => {
    const { page, button, source } = await visit()
    expect(button('循序升级').attributes('aria-pressed')).toBe('true')
    expect(source()).toBe('Students get experience.')
    expect(page.get('[aria-current="step"]').text()).toContain('换词')
    expect(page.findAll('.guided-navigation button').map(item => item.text())).not.toContain('下一步 · 补细节')
    await page.get('input#rewrite-draft').setValue('gain')
    await page.get('.rewrite-form').trigger('submit')
    expect(page.get('.verdict').text()).toBe('改写正确。')
    await button('下一步 · 补细节').trigger('click')
    expect(source()).toBe('Students gain experience.')
    await button('看补写提示').trigger('click')
    expect(page.get('#rewrite-hint').text()).toContain('by + 动名词')
    await button('查看答案').trigger('click')
    expect(page.get('.review-note').text()).toContain('至少隔 3 组')
    await button('收起答案').trigger('click')
    await button('下一步 · 改句式').trigger('click')
    expect(source()).toBe('Students gain experience by volunteering.')
    expect(page.get('[aria-current="step"]').text()).toContain('改句式')
    await page.get('textarea#rewrite-draft').setValue('By volunteering, students gain experience.')
    await page.get('.rewrite-form').trigger('submit')
    await button('对照原句到升级句').trigger('click')
    expect(page.findAll('#rewrite-ladder p').map(item => item.text())).toEqual([
      'Students get experience.',
      'Students gain experience.',
      'Students gain experience by volunteering.',
      'By volunteering, students gain experience.',
    ])
    await button('下一组').trigger('click')
    expect(source()).toBe('Exercise helps students.')
    expect(page.find('#rewrite-ladder').exists()).toBe(false)
  })

  it('uses a separate guided series for CET-6 and starts it again at the first step on level changes', async () => {
    const { page, button, level, source } = await visit()
    await button('换一组').trigger('click')
    await button('查看答案').trigger('click')
    await button('下一步 · 补细节').trigger('click')
    await level('CET-6')
    expect(source()).toBe('The team checked the data.')
    expect(page.get('[aria-current="step"]').text()).toContain('换词')
    await level('CET-4')
    expect(source()).toBe('Students go to the library.')
    expect(page.find('#rewrite-reference').exists()).toBe(false)
  })

  it('uses the single top-right book switch, keeps the difficulty and selects six different banks', async () => {
    const { page, level, difficulty, source } = await visit('专项练习')
    for (const book of ['CET-4', 'CET-6'] as const) {
      await level(book)
      for (const [index, id] of (['word', 'phrase', 'structure'] as const).entries()) {
        await difficulty(['简单', '中等', '困难'][index])
        expect(source()).toBe(writingRewrites[book][id][0].source)
        expect(page.get('.question-count').text()).toBe('第 1 / 40 题')
      }
    }
    await level('CET-4')
    expect(source()).toBe(writingRewrites['CET-4'].structure[0].source)
    expect(page.findAll('.cet-level-btn')).toHaveLength(2)
    expect(page.get('.rewrite-practice').text()).not.toMatch(/CET-[46]/)
  })

  it('checks inflected replacements, accepts fitting alternatives and reads the complete reference', async () => {
    const { page, button } = await visit('专项练习')
    expect(page.get('mark').text()).toBe('get')
    expect(button('检查改写').attributes('disabled')).toBeDefined()
    expect(page.get('.actions').text()).toContain('查看答案')
    expect(page.get('.actions').text()).not.toContain('提示')
    await page.get('input#rewrite-draft').setValue('get')
    await page.get('form').trigger('submit')
    expect(page.get('.verdict').text()).toContain('原表达')
    await page.get('#rewrite-draft').setValue('  GAIN.  ')
    await page.get('form').trigger('submit')
    expect(page.get('.verdict').text()).toBe('改写正确。')
    expect(page.find('.review-note').exists()).toBe(false)
    await button('朗读整句').trigger('click')
    expect(audioManager.playOnlineAudio).toHaveBeenCalledWith('Students can acquire useful skills through volunteering.')
  })

  it('offers a phrase clue before the answer and returns the revealed card after three other prompts', async () => {
    const { page, button, difficulty, source } = await visit('专项练习')
    await difficulty('中等')
    const first = source()
    expect(page.get('.actions').text()).not.toContain('查看答案')
    await button('看用法提示').trigger('click')
    expect(page.get('#rewrite-hint').text()).toContain('able')
    expect(page.text()).not.toContain('are able to')
    await button('查看答案').trigger('click')
    expect(page.get('#rewrite-reference .english-line').text()).toBe('Our classmates are able to solve the problem together.')
    const others = new Set<string>()
    for (let i = 0; i < 3; i++) {
      await button('下一题').trigger('click')
      expect(source()).not.toBe(first)
      others.add(source())
    }
    expect(others.size).toBe(3)
    await button('下一题').trigger('click')
    expect(source()).toBe(first)
    expect(page.get('.question-count').text()).toContain('复练')
    expect(page.get<HTMLInputElement>('#rewrite-draft').element.value).toBe('')
    expect(page.find('#rewrite-reference').exists()).toBe(false)
    expect(page.find('#rewrite-hint').exists()).toBe(false)
  })

  it('restores separate book and difficulty progress and clears the previous prompt’s feedback', async () => {
    const original = await visit('专项练习')
    await original.difficulty('困难')
    await original.button('下一题').trigger('click')
    const cet4 = original.source()
    await original.level('CET-6')
    await original.button('下一题').trigger('click')
    await original.button('下一题').trigger('click')
    const cet6 = original.source()
    await original.button('查看答案').trigger('click')
    await original.level('CET-4')
    expect(original.source()).toBe(cet4)
    expect(original.page.find('#rewrite-reference').exists()).toBe(false)
    pages.pop()!.unmount()
    const resumed = await visit()
    expect(resumed.source()).toBe(cet4)
    expect(resumed.page.get('.question-count').text()).toBe('第 2 / 40 题')
    await resumed.level('CET-6')
    expect(resumed.source()).not.toBe(cet6)
    expect(resumed.page.get('.question-count').text()).toBe('第 4 / 40 题')
  })

  it('allows a full-sentence retry and compares an unlisted rewrite without marking it incorrect', async () => {
    const { page, difficulty } = await visit('专项练习')
    await difficulty('困难')
    const draft = page.get('textarea#rewrite-draft')
    await draft.setValue('Only after class did the rule make sense to me.')
    await page.get('form').trigger('submit')
    expect(page.get('.verdict').text()).toContain('尚未收录')
    expect(page.find('#rewrite-reference').exists()).toBe(false)
    await draft.setValue('Only after the lesson. Did I understand the rule?')
    await page.get('form').trigger('submit')
    expect(page.get('.verdict').text()).toContain('尚未收录')
    await draft.setValue('only after the lesson  did I understand the rule.')
    await page.get('form').trigger('submit')
    expect(page.get('.verdict').text()).toBe('改写正确。')
    expect(page.get('#rewrite-reference').text()).toContain('did 承担')
  })

  it('serves all 40 fresh prompts before cycling when no reviews were requested', async () => {
    const { page, button, source } = await visit('专项练习')
    const first = source()
    const prompts = new Set([first])
    for (let i = 1; i < 40; i++) {
      await button('下一题').trigger('click')
      prompts.add(source())
    }
    expect(prompts.size).toBe(40)
    expect(page.get('.question-count').text()).toBe('第 40 / 40 题')
    expect(page.get('.navigation').text()).toContain('可继续循环练习')
    await button('下一题').trigger('click')
    expect(source()).toBe(first)
  })
})
