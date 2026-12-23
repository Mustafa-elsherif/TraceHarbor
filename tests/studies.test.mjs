import {readFileSync} from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import {evaluate,route} from '../web/review.mjs'
import {totals,notify} from '../web/notify.mjs'
const recheck=JSON.parse(readFileSync('web/recheck.json'))
const streams=JSON.parse(readFileSync('web/bell.json'))
test('all review thresholds match the independent Python experiment',()=>{
 for(const [model,v] of Object.entries(recheck.models)){
  for(const entry of v.curve){
   const result=evaluate(recheck.cases,model,entry.threshold)
   for(const key of ['fp','fn','auto'])assert.equal(result[key],entry[key],model+' '+entry.target)
  }
 }
})
test('ground truth is not a routing input',()=>{
 assert.deepEqual(route([1,.4,.6,1],'Blend',.2),route([1,.4,.6,0],'Blend',.2))
})
test('repeat pages do not inflate detected windows',()=>{
 const r=notify({signals:{a:[[1,1],[3,1],[5,1],[7,1]]},events:[[1,5]]},'a',.95,1,3)
 assert.deepEqual([r.hits,r.outside,r.suppressed],[1,1,1])
})
test('enforce the rolling pager cap including across adjacent blocks',()=>{
 for(const model of ['Z','MAD','Vote','Forest']){
   const r=totals(streams,model,.95,1,3)
   for(const {sent} of r.runs)sent.slice(3).forEach((x,i)=>assert.ok(x.time-sent[i].time>=288))
 }
})
