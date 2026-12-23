// Replay all supported caps without reading any live account.
import {readFileSync} from 'node:fs'
import {totals} from '../web/notify.mjs'
const data=JSON.parse(readFileSync(new URL('../web/bell.json',import.meta.url)))
const candidates=[]
for(const model of ['MAD','Z','Forest','Vote'])
 for(const threshold of [.95,.98,.99,.995])
  for(const cooldown of [1,6,12,24])
   for(const budget of [1,3,6,288]){
    const {hits,outside,sent}=totals(data,model,threshold,cooldown,budget)
    candidates.push({model,threshold,cooldown,budget,hits,outside,sent})
   }
function dominates(a,b){
 return a.hits>=b.hits && a.outside<=b.outside && a.sent<=b.sent &&
  (a.hits>b.hits || a.outside<b.outside || a.sent<b.sent)
}
const frontier=candidates.filter(b=>!candidates.some(a=>dominates(a,b)))
console.log(JSON.stringify({evaluated:candidates.length,frontier:frontier.sort((a,b)=>a.sent-b.sent)},null,2))
