export const steps=['划关键词','全文聚焦','同义替换','取证据','选答案','复盘']
const phases=['mark','locate','pair','evidence','answer','review']
const allowed=[
 {short:'只挑能缩小范围的词，试试删掉题型套话。',anchor:'先圈对象，再找时间、动作或研究来源。'},
 {context:'从完整文章里找有区分度的表达，拖选需要细读的范围。',scope:'对比两个候选段，检查对象是否一致。'},
 {direction:'把两个表达译成同一件事，顺序和程度都要保留。',form:'注意词性变化，名词可能被改写成形容词。'},
 {context:'遇到代词，先查它指的对象。',partial:'把你圈的条件逐一放回证据，哪一项还缺依据？'},
 {scope:'只保留与原句对象、时间、语气都一致的选择。'},
 {review:'回到原文检查漏掉的条件。'}
]
export function guard(stage,proposal,exam=false){
 if(exam||!Number.isInteger(stage)||!allowed[stage])return ''
 const a=allowed[stage]
 if(proposal&&Object.keys(proposal).sort().join(',')==='hint,phase'&&proposal.phase===phases[stage]&&typeof proposal.hint==='string'&&Object.hasOwn(a,proposal.hint))return a[proposal.hint]
 return Object.values(a)[0]
}
export function splitStem(q){
 const tokens=q.question.split(/\s+/)
 const masks=q.focus.map(f=>{
 const start=q.question.toLowerCase().indexOf(f.toLowerCase())
 if(start<0)throw Error('题干缺少关键词')
 const offset=q.question.slice(0,start).trim().split(/\s+/).filter(Boolean).length
 return f.split(/\s+/).map((_,i)=>offset+i)
 })
 return {tokens,masks}
}
export function validate(q){
 const {tokens,masks}=splitStem(q)
 const lines=Object.assign({},...Object.values(q.paras))
 const found=[q.proof,q.decoy,...q.context?[q.context]:[]].every(k=>lines[k])
 if(!found||!Object.hasOwn(q.options,q.key)||!lines[q.proof].toLowerCase().includes(q.words[q.right].toLowerCase())||new Set(q.words).size!==3||!masks.every(m=>m.every(i=>i<tokens.length)))throw Error('题文与证据未对齐')
}
export function checkStep(q,state){
 const {tokens,masks}=splitStem(q)
 const {stage,marks,pair,evidence,answer,opened,exam}=state
 if(stage===0){
 if(!marks.length||!marks.every(i=>Number.isInteger(i)&&tokens[i]))return '先在题干上划词。'
 if(marks.length===tokens.length)return '整句都被标记了。请留下最有区分度的词。'
 }
 if(stage===1&&(!opened.length||opened.some(n=>!Object.hasOwn(Object.assign({},...Object.values(q.paras)),n))))return '先在全文里拖选或点选想细读的句子。'
 if(stage===2&&(!Number.isInteger(pair)||pair<0||pair>=q.words.length))return '请选择对应的表达。'
 if(stage===3){
 const lines=Object.assign({},...Object.values(q.paras))
 if(!Array.isArray(evidence)||!evidence.length||evidence.some(n=>!opened.includes(n)||!Object.hasOwn(lines,n)))return '请点选聚焦区里的原句。'
 if(!exam&&q.context&&evidence.includes(q.proof)&&!evidence.includes(q.context))return opened.includes(q.context)?'再选出能解释代词指向的那一句。':'这句话中有代词。展开前一句确认指代。'
 }
 if(stage===4&&!Object.hasOwn(q.options,answer))return '请选择答案。'
 if(stage<0||stage>=5||!Number.isInteger(stage))return '本题已结束。'
 return ''
}
export function grade(q,s){
 const {masks}=splitStem(q)
 const required=[q.proof,q.context].filter(Boolean)
 const evidence=Array.isArray(s.evidence)&&s.evidence.length===required.length&&required.every(n=>s.evidence.includes(n)&&s.opened.includes(n))
 return {focus:masks.filter(m=>m.every(i=>s.marks.includes(i))).length,pair:s.pair===q.right,answer:q.key===s.answer,evidence}
}
