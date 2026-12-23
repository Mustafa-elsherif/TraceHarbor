import test from 'node:test';
import assert from 'node:assert/strict';
import {summarize} from '../web/view.mjs';
import cases from '../web/cases.json' with {type:'json'};
test('all charts fit the viewport and end at the selected alert',()=>{
 for(const c of cases){
  const v=summarize(c);
  assert.equal(v.bars.length,16);
  assert.ok(v.bars.every(b=>b.h<=120.0001&&b.h>=0));
  assert.equal(v.bars.at(-1).minute,c.event.minute);
 }
});
test('unexplained alerts remain inconclusive',()=>{
 assert.match(summarize(cases.find(c=>!c.signals.length)).summary,/cannot identify/);
});
