import {pairs} from './paraphrases'
import {senseNotes} from './senseNotes'
import related from './contextExamples.json'

const meanings={5:'经常',19:'极少',23:'很长时间'}
const contextNotes={
 'regularly':'这里说节目常在收视榜前列，强调反复出现。表示固定间隔时，regularly 还带有规律性。',
 'seldom':'seldom effective 指这些培训很少奏效。和 rarely 一样，放在系动词后，仍保留偶尔奏效的可能。',
 'negative impact':'impact 在这里是名词，后接 on 引出受到影响的可可产量。serious 还限定了影响程度。',
 'negative effects':'effects 是复数名词。原文中 neutralize 的宾语是食用这些产品带来的负面影响。',
 'negatively affects':'从名词 impact 换成动词 affect，受影响的对象直接作宾语。此处说高温对学生表现的影响。',
 'a long time':'这里说平静下来需要很长时间。与另一篇的 a very long time 相比，少了程度强化。',
 'presumably':'作者据此推测孩子喜欢这项活动的原因，语气接近 probably，侧重从已有信息作推断。'
}
export const senses=pairs.map(p=>{
 const info=senseNotes[p.id]
 const terms=[{text:p.a,kind:'article',role:'原文',color:'#85eeff',source:p},
  {text:p.b,kind:'question',role:p.side,color:'#ffe2aa',source:p}]
 const seen=new Set(terms.map(t=>t.text.toLowerCase()))
 for(const ex of related.examples.filter(ex=>ex.group===p.id)){
  seen.add(ex.expr.toLowerCase())
  terms.push({text:ex.expr,kind:'related',color:'#9cf5cd',source:ex,role:'跨卷用例',note:contextNotes[ex.expr]})
 }
 for(const text of info.variants){
  if(!seen.has(text.toLowerCase()))terms.push({text,role:'拓展写法',kind:'practice',color:'#d7c3ff'})
 }
 const title=meanings[p.id]||info.title
 return {...p,terms,title,note:info.note,search:[title,p.meaning,p.left,p.right,...terms.map(t=>t.text)].join(' ').toLowerCase()}
})
