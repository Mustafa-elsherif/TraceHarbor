import {evaluate} from './review.mjs'
const $=id=>document.getElementById(id)
const data=await (await fetch('recheck.json')).json()
const pct=v=>(v*100).toFixed(2)+'%'
for(const p of data.models.ExtraTrees.curve)$('target').add(new Option(p.target+'%',p.target))
$('target').value='10'
function inspect(x,active){
 for(const b of $('queue').children)b.classList.toggle('current',b===active)
 $('case').textContent='UCI / ROW '+x.id
 $('decision').textContent=x.decision.toUpperCase()
 $('reason').textContent=x.decision==='review'?'Inside the review band':'Automatic decision'
 $('scores').replaceChildren()
 for(const [k,v] of [['Linear score',x.linear],['Tree score',x.trees],['Selected score',x.score]]){
  const track=document.createElement('div'),value=document.createElement('div')
  track.className='meter';value.style.width=pct(v);track.append(value)
  $('scores').append(k+' · '+pct(v),track)
 }
 $('explain').textContent=(x.linear>=.5)===(x.trees>=.5)?'Both models vote the same way. The queue depends on uncertainty in the selected score.':'The two models disagree. The review rule uses only the selected score.'
 $('label').textContent=''
 $('truth').onclick=()=>{$('label').textContent=x.label?'Recorded as phishing':'Recorded as legitimate'}
}
function render(){
 const k=$('model').value
 const curve=data.models[k].curve
 const v=curve[$('target').selectedIndex]
 const r=evaluate(data.cases,k,v.threshold)
 $('summary').textContent=r.auto+' AUTOMATIC   /   '+r.queue.length+' FOR REVIEW   /   '+data.cases.length+' TOTAL'
 $('rate').textContent=pct(v.error)
 $('counts').textContent=r.fp+' false flags and '+r.fn+' missed phishing cases among '+r.auto+' automatic decisions.'
 $('queue').replaceChildren();$('curve').replaceChildren()
 for(const item of r.queue){
   const b=document.createElement('button')
   b.textContent='#'+item.id+' · '+pct(item.uncertainty)
   b.onclick=()=>inspect(item,b);$('queue').append(b)
 }
 if(!r.queue.length)$('queue').textContent='Queue empty. Showing an automatic case.'
 inspect(r.queue[0]||r.routed[0],$('queue').firstElementChild)
 for(const s of curve){
   const b=document.createElement('button'),label=document.createElement('span')
   b.title=pct(s.error)+' automatic error';label.textContent=s.target;b.append(label)
   b.style.height=Math.max(3,100*s.error/.08)+'%'
   if(s===v)b.className='current'
   b.onclick=()=>{$('target').value=String(s.target);render()}
   $('curve').append(b)
 }
 $('download').onclick=()=>{
   const a=document.createElement('a')
   a.href=URL.createObjectURL(new Blob([JSON.stringify({model:k,threshold:v.threshold,rows:r.queue.map(({id,score})=>({id,score}))})],{type:'application/json'}))
   a.download='recheck.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
 }
}
$('model').onchange=$('target').onchange=render
render()
