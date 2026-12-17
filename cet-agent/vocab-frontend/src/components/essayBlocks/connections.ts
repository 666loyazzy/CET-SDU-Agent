export type Port = 'claim' | 'main' | 'debate' | 'analysis'
type Joint = { top: Port; bottom: Port }
export const joints: Record<number, Joint> = {
  1: { top:'claim', bottom:'main' },
  5: { top:'claim', bottom:'main' },
  2: { top:'main', bottom:'debate' },
  3: { top:'debate', bottom:'debate' },
  4: { top:'debate', bottom:'main' },
  6: { top:'main', bottom:'main' },
  7: { top:'main', bottom:'analysis' },
  8: { top:'analysis', bottom:'main' },
}

export const labels = ['', '开头', '反方', '让步', '反驳', '论点', '论证', '例证', '分析', '结尾']

export function outlet(id:number) {
  return id===1 ? joints[1].top : joints[id].bottom
}
export function inlet(id:number) {
  return id===9 ? joints[1].bottom : joints[id].top
}

export function connectionTip(before:number, after:number) {
  if (inlet(after)===outlet(before)) return ''
  if (after===5) return '论点要紧接开头'
  if (before===1) return '先放论点，再展开论述'
  if (before===7) return '例证后要接分析，说明例子支持什么观点'
  if (before===3) return '让步后要接反驳'
  if (before===2) return '反方后可接让步或直接反驳'
  if (after===8) return '分析要紧接例证'
  if (after===3) return '让步要紧接反方'
  return '反驳要紧接反方或让步'
}

export const nextStep: Record<number,number> = {1:5, 2:4, 3:4, 7:8}

export function chainFor(body:number[], id:number) {
  const start=body.indexOf(id)
  const chain=[id]
  if (start<0 || (id!==2 && id!==7)) return chain
  for (const next of body.slice(start+1)) {
    const last=chain[chain.length-1]
    if (outlet(last)==='main' || connectionTip(last,next)) break
    chain.push(next)
  }
  return chain
}

export function breaks(body:number[]) {
  const ids=[1,...body]
  return body.flatMap((id,i)=>{
    const message=connectionTip(ids[i],id)
    return message ? [{before:ids[i],after:id,message}] : []
  })
}

export function plan(body:number[], id:number, at?:number) {
  const placed=body.includes(id)
  const chain=chainFor(body,id)
  const rest=body.filter(n=>!chain.includes(n))
  const index=at ?? (placed ? body.indexOf(id) : rest.length)
  const left=rest[index-1] ?? 1
  const right=rest[index] ?? 9
  const order=[...rest.slice(0,index),...chain,...rest.slice(index)]
  const issues=breaks(order)
  const prior=breaks(body)
  const added=issues.find(e=>!prior.some(old=>old.before===e.before && old.after===e.after))
  let reason=''
  if (!Number.isInteger(index) || index<0 || index>rest.length) reason='请选择画布内的接缝'
  else if (issues.length && !(placed && at===undefined) && (added || issues.length>=prior.length)) {
    reason=(issues.find(e=>e.after===id) ?? added ?? issues[0]).message
  }
  return {order,chain,index,left,right,reason}
}

export function pickPosition(body:number[],id:number) {
  const end=plan(body,id)
  if (body.includes(id) || !end.reason) return end
  if (id!==3 && !breaks(body).length) return end
  for (let at=body.length-1;at>=0;at--) {
    const attempt=plan(body,id,at)
    if (!attempt.reason) return attempt
  }
  return end
}

export function stepPosition(body:number[],id:number,delta:number) {
  if (delta!==1 && delta!==-1) return
  const start=body.indexOf(id)
  const limit=body.length-chainFor(body,id).length
  for (let at=start+delta; at>=0 && at<=limit; at+=delta) {
    if (!plan(body,id,at).reason) return at
  }
}

export function repairOrder(body:number[]) {
  const rows=[[2,3,4],[6],[7,8]].map(row=>row.filter(n=>body.includes(n))).filter(row=>row.length)
  const rank=(row:number[])=>Math.min(...row.map(n=>body.indexOf(n)))
  const open=(row:number[])=>Number(!!nextStep[row[row.length-1]])
  rows.sort((a,b)=>open(a)-open(b) || rank(a)-rank(b))
  return [...body.filter(n=>n===5), ...rows.flat()]
}
