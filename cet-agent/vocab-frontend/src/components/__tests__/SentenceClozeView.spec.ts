import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'
import SentenceClozeView from '@/views/SentenceClozeView.vue'
import { sentenceBank } from '@/content/sentenceBank'
import { matchesKeyword, sentenceKey, sentenceTokens } from '@/utils/sentenceCloze'
import audioManager from '@/utils/audio'

vi.mock('@/utils/audio', () => ({
  default: { stopOnlineAudio: vi.fn(), playOnlineAudio: vi.fn().mockResolvedValue(new EventTarget()) },
}))

function openPractice() {
  return mount(SentenceClozeView, { attachTo: document.body })
}

const mounted: ReturnType<typeof openPractice>[] = []
function practice() {
  const wrapper = openPractice()
  mounted.push(wrapper)
  const button = (text: string) => {
    const match = wrapper.findAll('button').find(button => button.text() === text)
    if (!match) throw new Error(`Missing button: ${text}`)
    return match
  }
  return { wrapper, button, next: () => button('下一题').trigger('click') }
}

afterEach(() => {
  while (mounted.length) mounted.pop()!.unmount()
  localStorage.clear()
  vi.clearAllMocks()
})

describe('sentence keyword practice', () => {
  it('has a single English keyword inside each distinct sentence and accepts its listed alternatives', () => {
    for (const book of ['cet4', 'cet6']) {
      expect(sentenceBank.filter(entry => entry.book === book)).toHaveLength(32)
    }
    expect(new Set(sentenceBank.map(sentenceKey)).size).toBe(sentenceBank.length)
    expect(new Set(sentenceBank.map(entry => entry.publishedKey ?? sentenceKey(entry))).size).toBe(sentenceBank.length)
    for (const sentence of sentenceBank) {
      const wordCount = sentenceTokens(sentence.before + sentence.answer + sentence.after).length
      expect(wordCount).toBeGreaterThanOrEqual(9)
      expect(wordCount).toBeLessThanOrEqual(11)
      expect(sentence.before).toMatch(/[a-z]/i)
      expect(sentence.after).toMatch(/[a-z]/i)
      expect(sentence.chinese).toMatch(/[\u3400-\u9fff]/)
      expect(sentence.before + sentence.after).not.toMatch(/[\[\]]/)
      for (const word of [sentence.answer, ...(sentence.alternatives ?? [])]) {
        expect(sentenceTokens(word)).toEqual([{ start: 0, end: word.length, word }])
        expect(matchesKeyword(sentence, word.toUpperCase())).toBe(true)
      }
      expect(matchesKeyword(sentence, '')).toBe(false)
    }
  })

  it('switches banks from the existing navigation, restores the active level, and keeps reviews within that level', async () => {
    const { wrapper, button, next } = practice()
    const prompts = (book: 'cet4' | 'cet6') => sentenceBank.filter(entry => entry.book === book).map(entry => entry.before.trim())
    const four = prompts('cet4')
    const six = prompts('cet6')
    const prefix = () => wrapper.get('#cloze-before').text()
    const input = () => wrapper.get<HTMLInputElement>('.cloze-blank')
    expect(wrapper.get('main').text()).not.toMatch(/CET-[46]/)
    expect(prefix()).toBe(four[0])
    await input().setValue('unfinished')
    await button('查看答案').trigger('click')
    await next()
    expect(prefix()).toBe(four[1])
    await input().setValue('another attempt')
    await button('CET-6').trigger('click')
    expect(localStorage.getItem('cet-agent-level')).toBe('CET-6')
    expect(prefix()).toBe(six[0])
    expect(input().element.value).toBe('')
    expect(wrapper.find('#cloze-reference').exists()).toBe(false)
    expect(button('上一题').attributes('disabled')).toBeDefined()
    for (let i = 1; i <= 4; i++) {
      await next()
      expect(prefix()).toBe(six[i])
    }
    await button('CET-4').trigger('click')
    expect(prefix()).toBe(four[1])
    for (const expected of [four[2], four[3], four[0]]) {
      await next()
      expect(prefix()).toBe(expected)
    }
    expect(wrapper.get('.phrase-progress').text()).toBe('复练')
    await button('CET-6').trigger('click')
    expect(prefix()).toBe(six[4])
    mounted.pop()!.unmount()
    const restored = practice()
    await nextTick()
    expect(restored.wrapper.get('#cloze-before').text()).toBe(six[4])
    expect(restored.button('CET-6').classes()).toContain('active')
  })

  it('imports mixed history into both banks and assigns older personal sentences to the selected level once', async () => {
    const four = sentenceBank.filter(entry => entry.book === 'cet4')
    const six = sentenceBank.filter(entry => entry.book === 'cet6')
    const oldCustom = { before: 'Please ', answer: 'fold', after: ' the map carefully.', chinese: '请小心折叠地图。' }
    localStorage.setItem('cet-agent-level', 'CET-6')
    localStorage.setItem('cet-agent-custom-cloze-v1', JSON.stringify([oldCustom]))
    const history = [four[0], six[0], four[1], six[1], four[2], six[2]].map(entry => ({ key: entry.publishedKey ?? sentenceKey(entry) }))
    localStorage.setItem('cet-agent-sentence-review-v1', JSON.stringify({
      sequence: 1,
      pending: [{ key: history[0].key, order: 1, intervening: [history[1].key, history[2].key] }],
      scopes: { all: { nextNew: 6, index: 2, history } },
    }))
    const { wrapper, button, next } = practice()
    await nextTick()
    const prefix = () => wrapper.get('#cloze-before').text()
    expect(prefix()).toBe(six[0].before.trim())
    expect(wrapper.get('.phrase-progress').text()).toBe('1 / 33')
    expect(JSON.parse(localStorage.getItem('cet-agent-custom-cloze-v1')!)).toEqual([{ ...oldCustom, book: 'cet6' }])
    await button('CET-4').trigger('click')
    expect(prefix()).toBe(four[1].before.trim())
    expect(wrapper.get('.phrase-progress').text()).toBe('2 / 32')
    for (const expected of [four[2], four[3], four[4], four[0]]) {
      await next()
      expect(prefix()).toBe(expected.before.trim())
    }
    expect(wrapper.get('.phrase-progress').text()).toBe('复练')
    await button('CET-6').trigger('click')
    await next()
    expect(prefix()).toBe(six[1].before.trim())
  })

  it('restores a pending long-sentence review as a blank short prompt and reads the revised sentence', async () => {
    const oldEditor = sentenceKey({
      before: 'The editor struggled to ', answer: 'reconcile',
      after: ' the two eyewitness accounts until she realised that they described different moments.',
    })
    const oldFare = sentenceKey({
      before: 'You can claim ', answer: 'reimbursement',
      after: ' for the train fare, provided you enclose the original ticket with your application.',
    })
    localStorage.setItem('cet-agent-level', 'CET-6')
    localStorage.setItem('cet-agent-sentence-review-cet6-v1', JSON.stringify({
      sequence: 1,
      pending: [{ key: oldEditor, order: 1, intervening: [oldFare] }],
      scopes: { all: { nextNew: 2, index: 1, history: [{ key: oldEditor }, { key: oldFare }] } },
    }))
    const { wrapper, button, next } = practice()
    expect(wrapper.get('#cloze-after').text()).toBe('for travel by submitting your receipts.')
    for (const prefix of ['We found a', 'Extra evening buses could', 'The editor struggled to']) {
      await next()
      expect(wrapper.get('#cloze-before').text()).toBe(prefix)
    }
    expect(wrapper.get('.phrase-progress').text()).toBe('复练')
    expect(wrapper.get<HTMLInputElement>('.cloze-blank').element.value).toBe('')
    expect(wrapper.get('#cloze-after').text()).toBe('the two conflicting eyewitness accounts.')
    await button('查看答案').trigger('click')
    await button('朗读整句').trigger('click')
    expect(audioManager.playOnlineAudio).toHaveBeenCalledWith('The editor struggled to reconcile the two conflicting eyewitness accounts.')
  })

  it('saves personal questions in the authoring level and keeps the other bank and its history independent', async () => {
    const { wrapper, button, next } = practice()
    await button('CET-6').trigger('click')
    await button('用自己的句子出题').trigger('click')
    await wrapper.get('textarea').setValue('Please fold the map carefully.')
    await button('fold').trigger('click')
    await wrapper.get('.custom-cloze').trigger('submit')
    expect(wrapper.get('#cloze-before').text()).toBe('Please')
    expect(wrapper.get('.phrase-progress').text()).toBe('33 / 33')
    await button('CET-4').trigger('click')
    expect(wrapper.get('.phrase-progress').text()).toBe('1 / 32')
    expect(button('上一题').attributes('disabled')).toBeDefined()
    await next()
    await button('CET-6').trigger('click')
    expect(wrapper.get('#cloze-after').text()).toBe('the map carefully.')
    expect(wrapper.get('.phrase-progress').text()).toBe('33 / 33')
    expect(JSON.parse(localStorage.getItem('cet-agent-custom-cloze-v1')!)[0].book).toBe('cet6')
  })

  it('mounts an empty inline blank, allows corrections, and accepts a fitting synonym', async () => {
    const { wrapper, button, next } = practice()
    expect(wrapper.get('a[href$="#/cloze"]').attributes('aria-selected')).toBe('true')
    const prompt = wrapper.get('.cloze-prompt')
    const blank = prompt.get<HTMLInputElement>('input')
    expect(prompt.findAll('input')).toHaveLength(1)
    expect(prompt.text()).toContain('travel costs into')
    expect(prompt.text()).toContain('when choosing a hotel.')
    expect(blank.element.value).toBe('')
    expect(wrapper.text()).not.toContain('account')
    expect(button('检查答案').attributes('disabled')).toBeDefined()
    await blank.setValue('accounts')
    await wrapper.get('form').trigger('submit')
    expect(blank.attributes('aria-invalid')).toBe('true')
    expect(wrapper.find('.typing-burst--wrong').exists()).toBe(true)
    await blank.setValue('wrong answer')
    await wrapper.get('form').trigger('submit')
    expect(blank.attributes('aria-invalid')).toBe('true')
    await blank.setValue('  CONSIDERATION  ')
    await wrapper.get('form').trigger('submit')
    expect(wrapper.get('.phrase-status').text()).toBe('填对了！')
    expect(wrapper.find('.typing-burst--complete').exists()).toBe(true)
    expect(document.activeElement).toBe(button('下一题').element)
    await button('查看答案').trigger('click')
    expect(wrapper.find('.review-note').exists()).toBe(false)
    await next()
    expect(blank.element.value).toBe('')
    expect(wrapper.get('#cloze-before').text()).toContain('Could you give me')
    expect(wrapper.find('#cloze-reference').exists()).toBe(false)
  })

  it('restores delayed reviews independently of phrase progress and reads the full reference', async () => {
    const phraseProgress = '{"sequence":3,"pending":[],"scopes":{}}'
    localStorage.setItem('cet-agent-phrase-review-v1', phraseProgress)
    const { wrapper, button, next } = practice()
    await button('查看答案').trigger('click')
    expect(wrapper.get('#cloze-reference strong').text()).toBe('account')
    await button('朗读整句').trigger('click')
    expect(audioManager.playOnlineAudio).toHaveBeenCalledWith('We took travel costs into account when choosing a hotel.')
    expect(wrapper.get('.review-note').text()).toContain('3 道其他题')
    await next()
    const second = wrapper.get('.cloze-prompt').text()
    mounted.pop()!.unmount()
    const resumed = practice()
    expect(resumed.wrapper.get('.cloze-prompt').text()).toBe(second)
    const intervening = new Set([second])
    for (let i = 0; i < 2; i++) {
      await resumed.next()
      intervening.add(resumed.wrapper.get('.cloze-prompt').text())
    }
    expect(intervening.size).toBe(3)
    await resumed.next()
    expect(resumed.wrapper.get('.phrase-progress').text()).toBe('复练')
    expect(resumed.wrapper.get('#cloze-before').text()).toContain('travel costs into')
    expect(resumed.wrapper.get<HTMLInputElement>('.cloze-blank').element.value).toBe('')
    expect(resumed.wrapper.text()).not.toContain('account')
    expect(localStorage.getItem('cet-agent-phrase-review-v1')).toBe(phraseProgress)
  })

  it('lets the author choose the exact occurrence, preserves punctuation, and restores a personal exercise', async () => {
    const { wrapper, button } = practice()
    await button('用自己的句子出题').trigger('click')
    const text = wrapper.get('textarea')
    await text.setValue('Think twice.')
    expect(button('加入并练习').attributes('disabled')).toBeDefined()
    const original = "I can't decide where to put the book, so I'll put it here."
    await text.setValue(original)
    expect(wrapper.get('.cloze-tokens').text()).toBe(original)
    const occurrences = wrapper.findAll('.cloze-tokens button').filter(token => token.text() === 'put')
    expect(occurrences).toHaveLength(2)
    await occurrences[1].trigger('click')
    await wrapper.get('#custom-translation').setValue('我拿不定主意把书放哪儿，还是先放这儿吧。')
    await wrapper.get('.custom-cloze').trigger('submit')
    expect(wrapper.find('textarea').exists()).toBe(false)
    expect(wrapper.get('#cloze-before').text()).toBe("I can't decide where to put the book, so I'll")
    expect(wrapper.get('#cloze-after').text()).toBe('it here.')
    expect(wrapper.get<HTMLInputElement>('.cloze-blank').element.value).toBe('')
    mounted.pop()!.unmount()
    const restored = practice()
    expect(restored.wrapper.get('#cloze-meaning').text()).toContain('把书放哪儿')
    await restored.button('查看答案').trigger('click')
    expect(restored.wrapper.get('.phrase-reference-line p').text()).toBe(original)
    await restored.button('用自己的句子出题').trigger('click')
    await restored.wrapper.get('textarea').setValue(original)
    await restored.wrapper.findAll('.cloze-tokens button').filter(token => token.text() === 'put')[1].trigger('click')
    expect(restored.button('加入并练习').attributes('disabled')).toBeDefined()
    await restored.wrapper.get('textarea').setValue('We can try this again.')
    expect(restored.button('加入并练习').attributes('disabled')).toBeDefined()
  })
})
