'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {parseSavedResult: parse} = require('./parse-saved-result.cjs');
const options = [{id:'A',label:'Museum'},{id:'B',label:'Park'}];
test('positive and multi-sentence unknown text retained',()=>{
  assert.deepEqual(parse('Selected A: Museum\nWithin budget. Verify hours.\nNew notice.',options,true),
    {kind:'selected',id:'A',label:'Museum',notice:'Within budget. Verify hours.\nNew notice.'});
});
test('conflict and B selection',()=>assert.equal(parse('Selected B: Park\nOver budget.',options,true).notice,'Over budget.'));
test('no notice',()=>assert.equal(parse('Selected B: Park',options,true).notice,null));
test('ambiguous label boundary falls back',()=>assert.equal(parse('Selected A: Museum annex',options,true).kind,'raw'));
test('unknown protocol and safety fall back unchanged',()=>{
  for(const [raw,ordinary] of [['Unknown old text',true],['Selected A: Museum',false]])
    assert.deepEqual(parse(raw,options,ordinary),{kind:'raw',text:raw});
});
test('duplicate ID fails safely',()=>assert.equal(parse('Selected A: Museum',[...options,options[0]],true).kind,'raw'));
test('display is repeatable',()=>assert.deepEqual(parse('Selected A: Museum',options,true),parse('Selected A: Museum',options,true)));
