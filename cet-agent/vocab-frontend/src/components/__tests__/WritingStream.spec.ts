import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import WritingView from '@/views/WritingView.vue'

let controller: ReadableStreamDefaultController<Uint8Array>
let wrapper: ReturnType<typeof mount>
const encoder = new TextEncoder()
const send = (event:string, data:unknown) => controller.enqueue(encoder.encode(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`))
beforeEach(() => {
  localStorage.clear()
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} })
  const stream = new ReadableStream<Uint8Array>({ start(value) { controller = value } })
  vi.stubGlobal('fetch', vi.fn(async (url:string) => {
    if (url.includes('review-stream')) return { ok:true, body:stream }
    if (url.endsWith('/models')) return { ok:true, json:async()=>({default:'deepseek-flash',models:[{id:'deepseek-flash',name:'Test model',description:''}]}) }
    return { ok:true, json:async()=>({themes:[],genres:[]}) }
  }))
  localStorage.setItem('cet-agent-writing-page', 'review')
  wrapper = mount(WritingView, { global:{stubs:{TopNav:true}} })
})
afterEach(() => { wrapper.unmount(); vi.unstubAllGlobals() })
async function start() {
  await flushPromises()
  await wrapper.findAll('textarea')[0].setValue('Describe a learning experience.')
  await wrapper.get('.essay-input').setValue('Practice helps me learn English.')
  await wrapper.findAll('button').find(button=>button.text()==='开始评审')!.trigger('click')
  await flushPromises()
}
describe('writing stream drives visible collaboration', () => {
  it('keeps the writing area before the collaboration diagram throughout review', async () => {
    function expectEditorFirst() {
      const panels = wrapper.findAll('.writing-page > .writing-layout, .writing-page > .writing-workflow')
      expect(panels).toHaveLength(2)
      expect(panels[0].find('#writing-topic').exists()).toBe(true)
      expect(panels[0].find('#writing-essay').exists()).toBe(true)
      expect(panels[1].get('h2').text()).toBe('多智能体协作评审')
    }
    await flushPromises()
    expectEditorFirst()
    await start()
    expectEditorFirst()
    send('node', { node:'fuse', data:{ final_result:{
      score:10, band:'B', route:'fuse', summary:'Sample', strengths:[], priorities:[], evidence:[]
    } } })
    send('done', {})
    controller.close()
    await flushPromises()
    expect(wrapper.get('.writing-layout.has-result .result-panel .score strong').text()).toBe('10')
    expectEditorFirst()
  })
  it('updates progressively and shows completion only after the done event', async () => {
    await start()
    expect(wrapper.get('[data-node="precheck"]').classes()).toContain('active')
    send('node',{node:'precheck',data:{precheck:{eligible:true}}})
    send('node',{node:'calibrate',data:{}})
    await flushPromises()
    expect(wrapper.get('[data-node="strict_rater"]').classes()).toContain('active')
    expect(wrapper.get('[data-node="lenient_rater"]').classes()).toContain('active')
    send('node',{node:'strict_rater',data:{}})
    await flushPromises()
    expect(wrapper.get('[data-node="strict_rater"]').classes()).toContain('completed')
    expect(wrapper.get('[data-node="lenient_rater"]').classes()).toContain('active')
    for (const [node,data] of [['lenient_rater',{}],['reliability_gate',{reliability:{stable:true}}],['fuse',{}],['score_dimensions',{}]]) send('node',{node,data})
    await flushPromises()
    expect(wrapper.get('.collaboration-status').text()).toBe('协作评审中')
    send('done',{})
    controller.close()
    await flushPromises()
    expect(wrapper.get('.collaboration-status').text()).toBe('报告已完成')
  })
  it('treats an abruptly closed stream as interrupted and preserves completed nodes', async () => {
    await start()
    send('node',{node:'precheck',data:{precheck:{eligible:true}}})
    controller.close()
    await flushPromises()
    expect(wrapper.get('.collaboration-status').text()).toBe('评审中断')
    expect(wrapper.get('[data-node="precheck"]').classes()).toContain('completed')
    expect(wrapper.get('[data-node="calibrate"]').classes()).toContain('interrupted')
    expect(wrapper.text()).toContain('评审连接已中断')
  })
})
