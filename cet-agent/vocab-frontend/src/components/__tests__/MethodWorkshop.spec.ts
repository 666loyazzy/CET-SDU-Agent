import { afterEach, describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import MethodWorkshop from '../MethodWorkshop.vue'
import { parseMethod } from '@/views/skillMarketData'

const lesson = {
  fit:'辨析程度词', limit:'先核对对象', example:'Prices rose slightly.',
  moves:['找出主语','标出变化','比较幅度'],
  tasks:['辨认','应用','迁移'].map((prompt,i)=>({
    prompt, options:['A','B','C'], answer:i, hints:['先看对象','再比方向','注意程度'].map((v,j)=>i===j?'':v), why:'完整依据'+i
  }))
}
const open = () => mount(MethodWorkshop,{props:{methodId:'lesson',lesson,coaching:true}})
afterEach(()=>localStorage.clear())
describe('方法实练',()=>{
  it('首次打开的级别继承旧练习，四级和六级从此各自续练', async()=>{
    localStorage.setItem('cet-method-drill-v1-lesson', JSON.stringify({
      stage:1, choices:[[0],[],[]], plan:[0,1,2], review:false, viewed:[],
    }))
    const openLevel = (level: 'CET-4'|'CET-6') => mount(MethodWorkshop,{props:{methodId:'lesson',lesson,level}})
    const six = openLevel('CET-6')
    expect(six.get('.prompt').text()).toBe('应用')
    six.unmount()
    const four = openLevel('CET-4')
    expect(four.get('.prompt').text()).toBe('辨认')
    await four.findAll('.option')[2].trigger('click')
    four.unmount()
    const again = openLevel('CET-6')
    expect(again.get('.prompt').text()).toBe('应用')
    again.unmount()
  })
  it('错项只给线索，订正后显示依据，切换页面继续做，复练仅包含错题', async()=>{
    let wrapper=open()
    await wrapper.findAll('.option')[2].trigger('click')
    expect(wrapper.text()).toContain('注意程度')
    expect(wrapper.text()).not.toContain('完整依据')
    await wrapper.findAll('.option')[0].trigger('click')
    expect(wrapper.text()).toContain('完整依据0')
    await wrapper.get('.forward').trigger('click')
    wrapper.unmount()
    wrapper=open()
    for(const n of [1,2]) {
      expect(wrapper.get('.prompt').text()).toBe(lesson.tasks[n].prompt)
      await wrapper.findAll('.option')[n].trigger('click')
      await wrapper.get('.forward').trigger('click')
    }
    expect(wrapper.get('.result').text()).toContain('2 / 3')
    await wrapper.get('.forward').trigger('click')
    expect(wrapper.get('.prompt').text()).toBe('辨认')
    await wrapper.findAll('.option')[0].trigger('click')
    await wrapper.get('.forward').trigger('click')
    expect(wrapper.get('.result').text()).toContain('1 / 1')
    wrapper.unmount()
  })
  it('讨论使用当前题目和选项，不附上答案',async()=>{
    const wrapper=open()
    await wrapper.findAll('.option')[1].trigger('click')
    await wrapper.get('.discuss').trigger('click')
    const text=String(wrapper.emitted('discuss')![0][0])
    expect(text).toContain('我选了 B')
    expect(text).not.toContain('完整依据')
    wrapper.unmount()
  })
  it('导入保留示范，拒绝缺失提示的题目',()=>{
    const skill={title:'练习',category:'阅读',summary:'原文',steps:['比较'],source:'',author:'',version:'2',workshop:lesson}
    expect(parseMethod(JSON.stringify(skill)).workshop).toEqual(lesson)
    expect(()=>parseMethod(JSON.stringify({...skill,workshop:{...lesson,tasks:[]}}))).toThrow()
  })
})
