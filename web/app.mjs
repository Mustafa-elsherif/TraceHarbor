import {summarize} from './view.mjs';
const $=id=>document.getElementById(id);
const [cases,m]=await Promise.all(['cases','metrics'].map(k=>fetch(k+'.json').then(r=>r.json())));
$('subtitle').textContent=m.events.toLocaleString('en-US')+' synthetic requests · '+m.alerts+' alerts · Showing the top '+cases.length+' Isolation Forest scores';
function add(parent,tag,text){
 const el=document.createElement(tag);el.textContent=text;parent.append(el);return el;
}
function select(c,button){
 const e=c.event,v=summarize(c);
 document.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
 $('title').textContent=e.service+' / '+e.region;
 $('state').textContent=c.state;
 $('time').textContent='Minute '+e.minute+' · Score above 1.0 triggers an alert';
 $('stats').replaceChildren();
 for(const [k,val] of v.facts){
  const el=add($('stats'),'div','');add(el,'small',k);add(el,'b',val);
 }
 $('graph').innerHTML=v.bars.map((b,i)=>`<rect x="${i*41+3}" y="${135-b.h}" width="32" height="${b.h}" rx="3" fill="${i===15?'#fbc264':'#54dabc'}"><title>Minute ${b.minute} · ${b.ms} ms</title></rect><text x="${i*41+3}" y="161" fill="#a2b9be" font-size="15">${b.minute}</text>`).join('')+`<path d="M0 ${v.baseline}H660" stroke="#fff" stroke-dasharray="5 5" stroke-width="2"/>`;
 const list=document.querySelector('ol');list.replaceChildren();
 c.steps.forEach(s=>add(list,'li',s.replaceAll('_',' ')));
 $('result').textContent=v.summary;
 $('peers').textContent=c.peers.length?'Other regions · '+c.peers.map(r=>r.region+' '+(r.alert?'flagged':'clear')).join(' · '):'Peer comparison skipped.';
}
for(const s of new Set(cases.map(c=>c.event.service)))add($('filter'),'option',s).value=s;
function refresh(){
 $('queue').replaceChildren();
 const rows=cases.filter(c=>!$('filter').value||c.event.service===$('filter').value);
 rows.forEach((c,i)=>{
  const e=c.event,b=add($('queue'),'button',''),label=add(b,'span','');
  add(label,'b',e.service+' / '+e.region);add(label,'small','Minute '+e.minute);
  add(b,'span',e.score.toFixed(3));b.onclick=()=>select(c,b);
  if(!i)select(c,b);
 });
 $('queue').scrollTo(0,0);
}
$('filter').onchange=refresh;refresh();
for(const [name,metrics] of [['Isolation Forest',m],['Median / MAD',m.robust_baseline]]){
 const row=add(document.querySelector('tbody'),'tr','');
 add(row,'td',name);
 for(const k of ['precision','recall','f1','average_precision'])add(row,'td',metrics[k].toFixed(3));
}
