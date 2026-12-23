export function notify(stream,model,threshold,cooldown,limit){
 const sent=[],hits=new Set()
 let suppressed=0,outside=0
 for(const [time,rank] of stream.signals[model]){
   if(rank<threshold)continue
   if((sent.length&&time-sent.at(-1).time<cooldown)||(sent.length>=limit&&time-sent.at(-limit).time<288)){
     suppressed++;continue
   }
   const index=stream.events.findIndex(([a,b])=>time>=a&&time<b)
   const kind=index<0?'outside':hits.has(index)?'repeat':'first'
   if(index>=0)hits.add(index);else outside++
   sent.push({time,rank,kind})
 }
 return {sent,hits:hits.size,outside,suppressed}
}
export function totals(streams,...opts){
 const runs=streams.map(s=>notify(s,...opts))
 const sum=k=>runs.reduce((n,r)=>n+r[k],0)
 return {hits:sum('hits'),outside:sum('outside'),sent:runs.reduce((s,r)=>s+r.sent.length,0),suppressed:sum('suppressed'),runs}
}
