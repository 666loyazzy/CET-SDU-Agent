import { mount } from '@vue/test-utils'
import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'
import Workflow from '../WritingWorkflow.vue'
import { advanceWritingFlow, newWritingFlow, writingNodeMetrics } from '@/utils/writingFlow'
beforeEach(()=>{vi.stubGlobal('ResizeObserver',class{observe(){} disconnect(){}})})
afterEach(()=>{vi.unstubAllGlobals()})
const ratings = [8,9,10].map((score,index)=>({rater:'strict',pass_index:index+1,score}))
describe('actual workflow measurements',()=>{
  it('retains each rater score through parallel events and exposes it on the existing node',()=>{
    let flow=advanceWritingFlow(newWritingFlow(),'strict_rater',{strict_results:ratings})
    flow=advanceWritingFlow(flow,'lenient_rater',{lenient_results:[{pass_index:1,score:11}]})
    const w=mount(Workflow,{props:{flow,running:true,error:'',finished:false}})
    expect(w.get('[data-node=strict_rater]').text()).toContain('8 / 15'); expect(w.get('[data-node=strict_rater]').text()).toContain('10 / 15'); expect(w.get('[data-node=lenient_rater]').text()).toContain('11 / 15')
    expect(w.get('[data-node=language_evidence]').find('.node-metrics').exists()).toBe(false); w.unmount()
  })
  it('shows only extra ratings at additional scoring and clears superseded reliability',()=>{
    let flow=advanceWritingFlow(newWritingFlow(),'reliability_gate',{reliability:{stable:false,strict:{median:9},lenient:{median:12},median_gap:3}})
    flow=advanceWritingFlow(flow,'additional_scoring',{strict_results:[...ratings,{pass_index:4,score:8},{pass_index:5,score:9}],lenient_results:[...ratings,{pass_index:4,score:11},{pass_index:5,score:10}]})
    expect(flow.metrics?.additional_scoring.map(m=>m.label)).toEqual(['严格 4','严格 5','宽松 4','宽松 5']); expect(flow.metrics?.reliability_gate).toBeUndefined()
  })
  it('does not invent expert scores or expose the invalid-input sentinel grade',()=>{
    expect(writingNodeMetrics('language_evidence',{language_evidence:{findings:[{quote:'one'},{quote:'two'}],summary:'good'}})).toEqual([{label:'证据',value:'2 条',kind:'evidence'}])
    expect(writingNodeMetrics('critic',{critic:{missed_evidence:[],disagreement_sources:['one']}})[0]).toEqual({label:'复核发现',value:'1 条',kind:'evidence'})
    expect(writingNodeMetrics('invalid',{final_result:{score:1,route:'invalid'}})).toEqual([])
    expect(writingNodeMetrics('strict_rater',{strict_results:[{pass_index:1,score:'9'},{pass_index:2,score:NaN},{pass_index:3,score:20}]})).toEqual([])
    expect(newWritingFlow().metrics).toBeUndefined()
  })
  it('distinguishes arbitration and actual dimension scores without backfilling missing values',()=>{
    expect(writingNodeMetrics('chief_examiner',{final_result:{score:12,route:'chief_examiner'}})).toEqual([{label:'裁决分',value:'12 / 15',kind:'score'}])
    expect(writingNodeMetrics('score_dimensions',{final_result:{score:12,dimensions:{grammar_accuracy:10,coherence:null}}})).toEqual([{label:'语法',value:'10 / 15',kind:'score'}])
  })
})
