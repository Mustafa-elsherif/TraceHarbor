import {totals} from './notify.mjs'
const $=id=>document.getElementById(id)
const rows=await (await fetch('bell.json')).json()
const controls=['model','threshold','cool','budget']
let index=0
function plot(canvas,row,run){
 const {width:w,height:h}=canvas,c=canvas.getContext('2d')
 const {samples,events}=row,lo=Math.min(...samples),hi=Math.max(...samples)
 const x=i=>i*w/samples.length,y=v=>h*.94-(v-lo)/Math.max(1e-9,hi-lo)*h*.86
 c.clearRect(0,0,w,h)
 c.fillStyle='#4b346a'
 for(const [a,b] of events)c.fillRect(x(a),0,x(b-a),h)
 c.strokeStyle='#9cbdfb';c.lineWidth=2;c.beginPath()
 samples.forEach((v,i)=>c.lineTo(x(i),y(v)));c.stroke()
 for(const p of run.sent){
   c.fillStyle=p.kind==='outside'?'#ffac69':'#94ff94'
   c.beginPath();c.arc(x(p.time),y(samples[p.time]),h>100?6:4,0,Math.PI*2);c.fill()
 }
}
function render(){
 const [model,threshold,cool,cap]=controls.map((id,i)=>i?Number($(id).value):$(id).value)
 const result=totals(rows,model,threshold,cool,cap)
 const raw=totals(rows,model,threshold,cool,288)
 $('detected').textContent=result.hits+' / '+rows.reduce((a,r)=>a+r.events.length,0)
 for(const [id,value] of [['sent',result.sent],['outside',result.outside],['muted',result.suppressed]])$(id).textContent=value
 $('delta').textContent='Without a cap at the same cooldown: '+raw.sent+' pages, '+raw.outside+' outside labels, '+raw.hits+' windows hit.'
 $('title').textContent=rows[index].name
 $('readout').textContent='Point at the trace to inspect a recorded value.'
 plot($('detail'),rows[index],result.runs[index])
 $('fleet').replaceChildren()
 rows.forEach((r,i)=>{
   const b=document.createElement('button'),s=document.createElement('span'),c=document.createElement('canvas')
   s.textContent=r.name;b.title=r.name;c.width=1000;c.height=48
   b.className=index===i?'on':''
   b.append(s,c,result.runs[i].hits+' / '+r.events.length)
   plot(c,r,result.runs[i]);b.onclick=()=>{index=i;render();$('title').scrollIntoView({block:'center'})}
   $('fleet').append(b)
 })
 $('save').onclick=()=>{
   const a=document.createElement('a')
   const log=rows.map((r,i)=>({metric:r.name,start:r.start,...result.runs[i]}))
   a.href=URL.createObjectURL(new Blob([JSON.stringify({model,threshold,cool,cap,log})],{type:'application/json'}))
   a.download='bellbudget.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
 }
}
$('detail').onpointermove=e=>{
 const s=rows[index].samples,i=Math.min(s.length-1,Math.floor(e.offsetX*s.length/e.target.clientWidth))
 $('readout').textContent='Sample '+(i+rows[index].start)+' · '+s[i]
}
controls.forEach(id=>$(id).onchange=render)
$('reset').onclick=()=>{controls.forEach((id,i)=>$(id).value=['MAD','0.99','12','3'][i]);index=0;render()}
render()
