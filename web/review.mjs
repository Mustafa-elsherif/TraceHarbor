// The router never sees outcomes. Join truth only in the scorer.
export function route([id,linear,trees],model,threshold){
 const score=model==='Logistic'?linear:model==='ExtraTrees'?trees:(linear+trees)/2
 const uncertainty=1-2*Math.abs(score-.5)
 const review=uncertainty>threshold
 return {id,linear,trees,score,uncertainty,decision:review?'review':score>=.5?'flag':'pass'}
}
export function evaluate(rows,model,threshold){
 const routed=rows.map(([id,a,b,label])=>({...route([id,a,b],model,threshold),label}))
 const fp=routed.filter(x=>x.decision==='flag'&&!x.label).length
 const fn=routed.filter(x=>x.decision==='pass'&&x.label).length
 const queue=routed.filter(x=>x.decision==='review').sort((a,b)=>b.uncertainty-a.uncertainty||a.id-b.id)
 return {fp,fn,queue,auto:rows.length-queue.length,routed}
}
