import nlp from 'compromise'
import { slots } from './content'
import type { Draft } from './composition'

export type Verdict = { passed: boolean; category: string; advice: string; suggestion: string }
type Word = { text:string; tags:string[] }
const reject = (category:string, advice:string, suggestion=''):Verdict => ({ passed:false, category, advice, suggestion })
const words = (text:string): Word[] => nlp(text).terms().json().map((t:{terms:Word[]}) => t.terms[0])
const has = (w:Word | undefined, tag:string) => w?.tags.includes(tag)
const finite = (w:Word) => !!(has(w,'Verb') && !has(w,'Gerund') && !has(w,'Infinitive') || has(w,'Modal'))

function clauseProblem(text:string, terms:Word[]) {
  const normalized = text.replace(/\bAI\b/g,'technology')
  const parts = normalized === text ? terms : words(normalized)
  const at = parts.findIndex((w,i)=>i>0 && (finite(w) || has(w,'Infinitive')))
  if (at < 1 || !parts.slice(0,at).some(w=>has(w,'Noun') || has(w,'Gerund') || /^(there|those|these|demand)$/i.test(w.text)))
    return reject('句子成分','这里需要一个有主语和谓语的分句，例如 students learn to check the facts。')
  const verb = parts[at].text.toLowerCase()
  const subject = parts.slice(0,at).reverse().find(w=>!has(w,'Adverb'))
  const noun = subject?.text.toLowerCase() || ''
  const plural = /^(we|they|you|these|those|people)$/.test(noun) || has(subject,'Plural')
  const singular = /^(he|she|it|this|that)$/.test(noun) || has(subject,'Singular')
  const simple = !parts.slice(0,at).some(w=>has(w,'Preposition') || /^(and|or|each|every|one|neither|either)$/i.test(w.text))
  if (simple && !has(parts[at],'Modal')) {
    const third = /^(is|has|does)$/.test(verb) || (has(parts[at],'PresentTense') && !has(parts[at],'Infinitive') && /s$/.test(verb))
    const base = /^(are|were|have|do)$/.test(verb) || (has(parts[at],'Infinitive') && !has(parts[at],'PastTense') && !/^(read|put|cut|set|let|cost|hit|hurt|spread|run)$/.test(verb))
    if ((plural && (third || /^(was|am)$/.test(verb))) || (singular && (base || verb==='am')) || (noun==='i' && (third || /^(are|were)$/.test(verb)))) {
      const replacement:Record<string,string> = {is:noun==='i'?'am':'are',are:noun==='i'?'am':'is',was:'were',were:'was',has:'have',have:'has',do:'does',does:'do'}
      return reject('主谓一致','检查主语与 '+verb+' 的搭配。'+(noun==='i'?'I 搭配 am 或动词原形。':plural?'复数主语用 are、have 或动词原形。':'第三人称单数在一般现在时要用单数谓语。'),replacement[verb]?text.replace(new RegExp('\\b'+verb+'\\b','i'),replacement[verb]):'')
    }
  }
  if (/^(are|is|was|were|am)$/.test(verb) && has(parts[at+1],'Infinitive'))
    return reject('动词形式','be 后不能直接接动词原形。写正在进行的动作时改用 -ing 形式，或去掉 be 使用一般时。')
  if (has(parts[at],'Modal') && (!parts[at+1] || /^(to|is|are|was|were|has|does)$/i.test(parts[at+1].text) || has(parts[at+1],'Gerund')))
    return reject('动词形式','情态动词 '+verb+' 后接动词原形，例如 can improve。')
}

export function inspect(draft:Draft,k:string,text:string):Verdict {
  const form=slots[k].form
  if (!/[a-z]/i.test(text) || /[^\x20-\x7e‘’“”–—]/.test(text) || /[<>{}[\]]/.test(text))
    return reject('拼写与标点','用英文填写这个空，检查是否夹有中文或占位符。')
  if (/(?:^|\s)([a-z]+)(?:\s+\1)(?=\s|$)/i.test(text) || /^[,.;:!?]/.test(text) || /[.!?]\s+[A-Z]/.test(text))
    return reject('拼写与标点','检查重复的单词和断句。这里的语料需要和前后文字连成一句。')
  const terms=words(text)
  if (/^(?:the|an?|to|at|in|for|of|with|and|by|about|will|would|should|may|can|is|are|was|were|am|does|has|have|but|because|that)$/i.test(terms[terms.length-1]?.text || ''))
    return reject('句子成分','检查语料末尾是否缺少宾语、谓语或补语。')
  if (!terms.length || terms.every(w=>/^(?:[bcdfghjklmnpqrstvwxyz]{5,}|[a-z])$/i.test(w.text)) || /(.)\1{3}/i.test(text))
    return reject('拼写与标点','请检查拼写，补全这段英文。')
  const same:Record<string,string>={badAction:'goodAction',goodAction:'badAction',badResult:'goodResult',goodResult:'badResult',surface:'depth',depth:'surface',avoid:'pursue',pursue:'avoid',benefit:'deeperBenefit',deeperBenefit:'benefit',assumption:'rebuttal',rebuttal:'assumption'}
  if(same[k] && draft.values[same[k]]?.toLowerCase()===text.toLowerCase())
    return reject('逻辑衔接','这段与「'+slots[same[k]].label+'」完全相同。换一个角度，写出两者的区别。')
  if (form==='完整句') {
    const links:Record<string,RegExp>={context:/^(in which|now that)\s+/i,reason:/^(because|since)\s+/i,assumption:/^that\s+/i,concession:/^(granted|since|that)\s+/i,rebuttal:/^(but|however|nonetheless|yet)\b,?\s+/i,lesson:/^that\s+/i,badResult:/^(so|as a result)\b,?\s+/i,goodResult:/^and\s+/i}
    if(links[k]?.test(text)) return reject('逻辑衔接','这里已有连接成分，直接接主语和谓语。',text.replace(links[k],''))
    const issue=clauseProblem(text,terms)
    if(issue) return issue
  } else if (form.startsWith('动词原形')) {
    if (/^to\s+/i.test(text)) return reject('动词形式','这个位置直接接动词原形，去掉开头的 to。',text.replace(/^to\s+/i,''))
    const verb=words('We can '+text).slice(2).find(w=>!has(w,'Adverb'))
    if (!verb || !has(verb,'Verb') || has(verb,'Gerund') || /^(is|are|was|were|has|does|can|will|to)$|(?:ing|ed|ies)$/i.test(verb.text) && !/^(bring|sing|ring|need|feed|lead|read|succeed|speed)$/i.test(verb.text) || (has(terms[0],'PresentTense')&&!has(terms[0],'Infinitive')&&/s$/i.test(terms[0].text)))
      return reject('动词形式','这里需要动词原形开头，例如 check the facts。')
  } else if(k==='practice') {
    if(/^by\s+/i.test(text)) return reject('介词搭配','句型里已经有 by，直接接动名词。',text.replace(/^by\s+/i,''))
    if(!/^(?:(?:not|[a-z]+ly)\s+)*[a-z-]+ing\b/i.test(text)) return reject('动词形式','by 后需要动名词，例如 checking the facts。')
  } else {
    if((k==='benefit'||k==='deeperBenefit')&&/^about\s+/i.test(text))
      return reject('介词搭配','句型里已经有 about，后面填名词或动名词。',text.replace(/^about\s+/i,''))
    if(k==='depth'||k==='surface') {
      const other=draft.values[same[k]]
      if(other && /^about\s/i.test(other)!==/^about\s/i.test(text))
        return reject('平行结构','表层和深层价值要平行。两边同时用 about 或都用名词短语。',/^about\s/i.test(text)?text.slice(6):'about '+text)
    }
    const boundary=terms.findIndex(w=>has(w,'Preposition'))
    const head = terms.slice(0,boundary<0?undefined:boundary).filter(w=>has(w,'Noun')).slice(-1)[0]
    if(k==='people'&&!terms.some(w=>has(w,'Plural'))) return reject('主谓一致','对比两组人时填复数人群，例如 college students。')
    if(k==='topic' && head && !/^\w+ing\b|\band\b/i.test(text) && (has(head,'Plural')&&!draft.plural || has(head,'Singular')&&draft.plural))
      return reject('主谓一致','核对主题单复数。调整上方「主题为复数」后再检测，关联句的谓语会一起变化。')
    const pred=terms.findIndex((w,i)=>i>0&&(finite(w)||has(w,'Infinitive'))&&!/ing$|ed$/i.test(w.text))
    const nominal=terms.some(w=>has(w,'Noun')||has(w,'Gerund')) || has(terms[0],'Adjective')&&/\bthought$/i.test(text)
    const relative=pred>=2 && has(terms[pred-1],'Pronoun') && has(terms[pred-2],'Noun')
    if(!nominal || pred>0 && !relative && has(terms[pred-1],'Noun') && !/\b(that|who|which|how|why|what|whether|where|when|while|as)\b/i.test(text))
      return reject('句子成分','这里需要名词或动名词短语，例如 independent thinking。')
  }
  return {passed:true,category:'通过',advice:'与当前句型的'+form+'要求相符。',suggestion:''}
}
