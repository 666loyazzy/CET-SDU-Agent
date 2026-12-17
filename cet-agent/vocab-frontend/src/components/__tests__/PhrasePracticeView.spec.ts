import { flushPromises, mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { afterEach, expect, it, vi } from 'vitest'
import PhrasePracticeView from '@/views/PhrasePracticeView.vue'
import type { PhrasePracticeState, PhraseQuestion } from '@/api/phrasePractice'
import type { Book } from '@/composables/vocabSession'

vi.mock('@/utils/audio', () => ({ default: { stopOnlineAudio: vi.fn(), playOnlineAudio: vi.fn() } }))

const initialQuestion: PhraseQuestion = {
  id: 'first', category: 'usage', chinese: '把某事考虑在内', context: '用于制定计划。',
  word_count: 4, reason: 'new', answers: [], matches: [], complete: false,
  checked: false, assisted: false, reference: null,
}

function snapshot(question: PhraseQuestion | null, revisions = 1, book: Book = 'cet4'): PhrasePracticeState {
  return {
    book, revision: revisions, scope: 'all', question, can_go_back: false, new_count: 40,
    due_count: 0, retry_count: Number(question?.assisted ?? false), stable_count: 0, next_due_at: null,
  }
}

function json(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), { status })
}

const wrappers: ReturnType<typeof mount>[] = []
afterEach(() => {
  wrappers.splice(0).forEach(wrapper => wrapper.unmount())
  vi.unstubAllGlobals()
  localStorage.clear()
})

async function practice() {
  const wrapper = mount(PhrasePracticeView, { attachTo: document.body })
  wrappers.push(wrapper)
  await flushPromises()
  return wrapper
}

it('opens the exercise immediately without an account or password form', async () => {
  const fetchMock = vi.fn(async () => json(snapshot(initialQuestion)))
  vi.stubGlobal('fetch', fetchMock)
  const wrapper = await practice()
  expect(wrapper.get('#phrase-prompt').text()).toBe('把某事考虑在内')
  expect(wrapper.find('input[type="password"]').exists()).toBe(false)
  expect(wrapper.findAll('.phrase-word')).toHaveLength(4)
  expect(fetchMock).toHaveBeenCalledTimes(1)
  expect(fetchMock).toHaveBeenCalledWith('/api/phrase-practice/exercise', expect.objectContaining({
    method: 'POST', credentials: 'same-origin', body: JSON.stringify({ action: 'start', book: 'cet4' }),
  }))
})

it('keeps the large word slots and uses the server for checking and revealing', async () => {
  let attempts = 0
  const fetchMock = vi.fn(async (_path: string, init?: RequestInit) => {
    if (_path === '/api/progress/events') return json({ok: true})
    const request = JSON.parse(String(init?.body))
    if (request.action === 'start') return json(snapshot(initialQuestion))
    if (request.action === 'reveal') return json(snapshot({ ...initialQuestion, assisted: true, reference: 'take something into account' }, 4))
    attempts++
    return json(snapshot({
      ...initialQuestion,
      checked: true, assisted: true, complete: attempts === 2, answers: request.answers,
      matches: [true, true, true, attempts === 2],
    }, attempts + 1))
  })
  vi.stubGlobal('fetch', fetchMock)
  const wrapper = await practice()
  const keyboard = wrapper.get<HTMLInputElement>('.phrase-keyboard-input')
  const slots = wrapper.findAll('.phrase-word')
  expect(slots).toHaveLength(4)
  expect(wrapper.get('.phrase-reference strong').text()).toBe('')

  document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 't', bubbles: true, cancelable: true }))
  await nextTick()
  expect(slots[0].text()).toBe('t')
  const paste = new Event('paste', { bubbles: true, cancelable: true })
  Object.defineProperty(paste, 'clipboardData', { value: { getData: () => 'take something into acount' } })
  keyboard.element.dispatchEvent(paste)
  await nextTick()
  await keyboard.trigger('keydown', { key: 'Enter' })
  await flushPromises()
  expect(slots[3].classes()).toContain('word-wrong')
  expect(wrapper.get('.phrase-status').text()).toContain('标红')
  expect(keyboard.element.selectionEnd).toBe('acount'.length)
  await keyboard.setValue('account')
  await keyboard.trigger('keydown', { key: 'Enter' })
  await flushPromises()
  expect(wrapper.get('.phrase-status').text()).toContain('稍后再独立练一次')
  const events = fetchMock.mock.calls.filter(([path]) => path === '/api/progress/events')
    .map(([, init]) => JSON.parse(String(init?.body)))
  expect(events).toMatchObject([
    {module:'phrases', action:'step', data:{step:'recall', correct:false}},
    {module:'phrases', action:'complete', data:{step:'retry', correct:true, assisted:true}},
  ])
  expect(events[0].data.activity_id).toBe(events[1].data.activity_id)
  expect(fetchMock.mock.calls.filter(call => String(call[1]?.body).includes('"check"'))).toHaveLength(2)

  await wrapper.get('button[aria-controls="phrase-reference"]').trigger('click')
  await flushPromises()
  expect(wrapper.get('.phrase-reference strong').text()).toBe('take something into account')
})

it('follows the existing top navigation level even when another level is loading', async () => {
  localStorage.setItem('cet-agent-level', 'CET-6')
  const books: Book[] = []
  let finishSix!: () => void
  const fetchMock = vi.fn(async (_path: string, init?: RequestInit) => {
    const { book } = JSON.parse(String(init?.body))
    books.push(book)
    if (book === 'cet4') return json(snapshot({ ...initialQuestion, chinese: '从长远来看' }))
    return new Promise<Response>(resolve => {
      finishSix = () => resolve(json(snapshot(initialQuestion, 1, 'cet6')))
    })
  })
  vi.stubGlobal('fetch', fetchMock)
  const wrapper = await practice()
  expect(books).toEqual(['cet6'])
  const [cet4, cet6] = wrapper.findAll('.cet-level-btn')
  await cet4.trigger('click')
  finishSix()
  await flushPromises()
  expect(wrapper.get('#phrase-prompt').text()).toBe('从长远来看')
  expect(wrapper.findAll('.phrase-filter select')).toHaveLength(1)
  await cet6.trigger('click')
  expect(wrapper.find('#phrase-prompt').exists()).toBe(false)
  finishSix()
  await flushPromises()
  expect(wrapper.get('#phrase-prompt').text()).toBe('把某事考虑在内')
  expect(books).toEqual(['cet6', 'cet4', 'cet6'])
})
