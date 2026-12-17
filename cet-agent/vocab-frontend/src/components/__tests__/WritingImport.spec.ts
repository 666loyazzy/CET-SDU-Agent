import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import WritingView from '@/views/WritingView.vue'

const mounted: { unmount: () => void }[] = []
beforeEach(() => localStorage.clear())
afterEach(() => {
  for (const page of mounted.splice(0)) page.unmount()
  vi.unstubAllGlobals()
})

async function openPage(fetchFile: (body: FormData) => Promise<Response>) {
  const fetcher = vi.fn(async (url: string, options?: RequestInit) => {
    if (url.endsWith('/import')) return fetchFile(options!.body as FormData)
    if (url.endsWith('/review-stream')) return new Response('event: done\ndata: {}\n\n')
    if (url.endsWith('/models')) return Response.json({ default: 'deepseek-flash', models: [] })
    return Response.json({ themes: [], genres: [] })
  })
  vi.stubGlobal('fetch', fetcher)
  localStorage.setItem('cet-agent-writing-page', 'review')
  const page = mount(WritingView, { global: { stubs: { WritingWorkflow: true } } })
  mounted.push(page)
  await flushPromises()
  const button = (text: string) => page.findAll('button').find(button => button.text() === text)!
  const field = (target: 'topic' | 'essay') => page.get<HTMLTextAreaElement>(`#writing-${target}`)
  async function select(target: 'topic' | 'essay', filename: string) {
    const input = page.get<HTMLInputElement>(`input[aria-label="${target === 'topic' ? '导入题目文件' : '选择作文文件'}"]`)
    Object.defineProperty(input.element, 'files', {
      configurable: true, value: [new File(['Sample'], filename)],
    })
    await input.trigger('change')
  }
  return { page, fetcher, button, field, select }
}

const recognized = (text: string, used_ocr = false) => Response.json({ text, used_ocr, unreadable_pages: [] })

it('imports and appends files, then sends only the edited text when the user starts review', async () => {
  const { field, button, fetcher, select } = await openPage(async body => {
    const file = body.get('file') as File
    if (body.get('target') === 'topic') return recognized('Write about a useful habit.')
    return file.name === 'first.jpg' ? recognized('My frend reads daily.', true) : recognized('Reading takes time.')
  })
  await select('topic', 'topic.docx')
  await select('essay', 'first.jpg')
  await flushPromises()
  expect(field('topic').element.value).toBe('Write about a useful habit.')
  expect(field('essay').element.value).toBe('My frend reads daily.')
  await button('追加一页').trigger('click')
  await select('essay', 'second.pdf')
  await flushPromises()
  expect(field('essay').element.value).toBe('My frend reads daily.\n\nReading takes time.')
  expect(fetcher.mock.calls.some(([url]) => url.endsWith('/review-stream'))).toBe(false)

  await field('essay').setValue('My friend reads daily.\n\nReading takes time.')
  await button('开始评审').trigger('click')
  await flushPromises()
  const submitted = fetcher.mock.calls.find(([url]) => url.endsWith('/review-stream'))
  expect(JSON.parse(submitted?.[1]?.body as string)).toMatchObject({
    topic: 'Write about a useful habit.', essay: 'My friend reads daily.\n\nReading takes time.',
  })
})

it('keeps drafts on import errors and routes late imports back to the initiating level', async () => {
  let finish!: (result: Response) => void
  const { page, field, button, select } = await openPage(async body => {
    if ((body.get('file') as File).name === 'damaged.pdf') return Response.json({ detail: '文件无法读取。' }, { status: 422 })
    return new Promise<Response>(resolve => { finish = resolve })
  })
  await field('topic').setValue('Topic 4')
  await field('essay').setValue('Existing essay 4')
  await select('essay', 'damaged.pdf')
  await flushPromises()
  expect(page.get('.import-error').text()).toBe('文件无法读取。')
  expect(field('essay').element.value).toBe('Existing essay 4')

  await select('essay', 'new.pdf')
  expect(button('开始评审').attributes('disabled')).toBeDefined()
  await button('CET-6').trigger('click')
  await field('essay').setValue('Draft 6')
  finish(recognized('Imported essay 4'))
  await flushPromises()
  expect(field('essay').element.value).toBe('Draft 6')
  await button('CET-4').trigger('click')
  expect(field('essay').element.value).toBe('Imported essay 4')
})
