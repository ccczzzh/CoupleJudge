'use strict';
// Run: node --test tests/test_saved_random_display.cjs
// Execute the real page with mocked hooks/APIs; no network or database access.
const assert = require('node:assert/strict');
const { test } = require('node:test');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');
const source = fs.readFileSync(path.join(__dirname, '../src/pages/decision-recommendation/index.tsx'), 'utf8');
const compiled = ts.transpileModule(source, { compilerOptions: {
  module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2017, jsx: ts.JsxEmit.ReactJSX
}}).outputText;
const positive = '按目前填写的信息，暂未发现这个方案违反双方条件；仍请核实实际安排。';
const conflict = '这个方案目前有未满足的条件，请先核对并调整预算、时间或必要安排。';
const ending = '这只是一份讨论建议，最终由双方自行决定并确认。';
const base = { option_a: '去书店', option_b: '去公园', reason_a: '安静', reason_b: '散步',
  title: '周末', couple_id: 'couple', invitation_status: 'accepted', status: 'completed' };
const saved = (side = 'B', strategy = 'option_b_feasible', tail = positive + ending, detail = base) => ({
  strategy, recommendation: `本次随机抽中了方案 ${side}：${detail[side === 'A' ? 'option_a' : 'option_b']}。${tail}`
});

function privacyModules() {
 const cache = {};
 function load(name) {
  if (cache[name]) return cache[name];
  const mod = {exports:{}}; cache[name] = mod.exports;
  const code = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../src/services', name + '.ts'), 'utf8'), {compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2017}}).outputText;
  vm.runInNewContext(code, {module:mod,exports:mod.exports,require:n=>load(n.replace('./',''))});
  return mod.exports;
 }
 return { PagePrivacyLease: load('page-privacy').PagePrivacyLease };
}

async function mount(recommendation, detail = base, identity = {}) {
  let cursor = 0, show;
  const state = [], calls = { reads: 0, posts: 0 };
  const hook = initial => {
    const i = cursor++;
    if (!(i in state)) state[i] = initial;
    return [state[i], value => { state[i] = typeof value === 'function' ? value(state[i]) : value; }];
  };
  const jsx = (type, props) => ({ type, props });
  const module = { exports: {} };
  const imports = {
    '../../components/privacy-page': { privacyPage: Content => () => Content({guard: new (privacyModules().PagePrivacyLease)()}) },
    react: { useEffect: fn => { show = fn; }, useState: hook, useRef: value => hook({ current: value })[0] },
    'react/jsx-runtime': { jsx, jsxs: jsx },
    '@tarojs/components': { View: 'View', Text: 'Text', Button: 'Button' },
    '@tarojs/taro': { useRouter: () => ({ params: { caseId: 'mock-case' } }), useDidShow: fn => { show = fn; } },
    '../../services/decision-api': {
      getDecisionDetail: async () => detail,
      getDecisionRecommendation: async () => { calls.reads++; return recommendation; },
      createDecisionRecommendation: async () => { calls.posts++; throw Error('Must not regenerate'); }
    },
    '../../services/couple-api': { getMyCouple: async () => ({ couple_id: 'couple', status: 'active',
      partner_a_id: 'user-a', partner_b_id: 'user-b', ...identity.couple }) },
    '../../services/auth-session': { getAuthSession: () => ({ userId: identity.userId || 'USER-A' }) }
  };
  const noRandom = Object.create(Math);
  noRandom.random = () => { throw Error('Must not redraw'); };
  vm.runInNewContext(compiled, { module, exports: module.exports, Math: noRandom,
    require: name => { assert.ok(name in imports, name); return imports[name]; }
  });
  const render = () => { cursor = 0; return module.exports.default(); };
  async function refresh() { render(); show(); await new Promise(resolve => setImmediate(resolve)); return render(); }
  const tree = await refresh();
  return { tree, calls, refresh };
}
function texts(node) {
  if (node == null || typeof node === 'boolean') return [];
  if (typeof node === 'string') return [node];
  if (Array.isArray(node)) return node.flatMap(texts);
  return texts(node.props?.children);
}
function has(tree, value) { assert.ok(texts(tree).includes(value), `Missing: ${value}`); }
function raw(tree, rec) { has(tree, rec.recommendation); assert.ok(!texts(tree).includes('本次选中的方案')); }

test('positive condition notice is rendered in reminder card', async () => {
  const { tree } = await mount(saved()); has(tree, '♡ 小提醒'); has(tree, positive + ending);
});
test('conflict notice retains every sentence', async () => {
  const { tree } = await mount(saved('B', 'neither_feasible', '提醒：' + conflict + ending));
  has(tree, conflict + ending);
});
test('Quick Decision weighted legacy format and pre-random prose remain supported', async () => {
  const rec = { strategy: 'keyword_weighted_random', recommendation: '本次通过关键词加权随机抽中了方案 A：去书店。这只是一份讨论建议，不代表该方案更正确；最后仍由双方自行决定并分别确认。' };
  has((await mount(rec)).tree, '去书店');
  const old = { strategy: 'guided_compromise', recommendation: '建议双方一起协商安排。' };
  raw((await mount(old)).tree, old);
});
for (const side of ['A', 'B']) test(`saved side ${side} determines selection`, async () => {
  const { tree } = await mount(saved(side)); has(tree, base[side === 'A' ? 'option_a' : 'option_b']);
  assert.ok(texts(tree).join('').includes(side === 'A' ? '来自我的方案' : '来自另一半的方案'));
});
for (const strategy of ['both_feasible', 'neither_feasible']) test(`${strategy} uses saved draw`, async () => {
  has((await mount(saved('B', strategy))).tree, '去公园');
});
test('feasibility strategy never overrides actual selection in either direction', async () => {
  has((await mount(saved('B', 'option_a_feasible'))).tree, '去公园');
  has((await mount(saved('A', 'option_b_feasible'))).tree, '去书店');
});
test('identical options preserve shared choice and explicit saved side', async () => {
  const detail = { ...base, option_b: base.option_a };
  const rec = { strategy: 'shared_choice', recommendation: '双方选择相同。条件提醒：请核实安排。' };
  raw((await mount(rec, detail)).tree, rec);
  const { tree } = await mount(saved('B', 'both_feasible', positive, detail), detail);
  assert.ok(texts(tree).join('').includes('来自另一半的方案'));
});
test('safety strategy cannot enter ordinary display even with random-looking text', async () => {
  const rec = saved('B', 'safety_support'); const { tree } = await mount(rec);
  raw(tree, rec); has(tree, '安全支持提示');
  assert.ok(!texts(tree).includes('继续：记录我们的最终决定'));
});
test('mismatched body and prefix-only match preserve original recommendation', async () => {
  for (const body of ['不同方案', '去公园附近']) {
    const rec = { ...saved(), recommendation: `本次随机抽中了方案 B：${body}。重要提醒。` };
    raw((await mount(rec)).tree, rec);
  }
});
test('unknown multiline notices retain all information; unknown boundary falls back', async () => {
  const tail = '新增重要提示：请先确认。\n第二条：不要忽略。最后一条无句号';
  has((await mount(saved('B', 'both_feasible', tail))).tree, tail);
  const rec = { ...saved(), recommendation: '本次随机抽中了方案 B：去公园\n重要提示：请先确认' };
  raw((await mount(rec)).tree, rec);
});
test('saved results on all completed states refresh with GET only and never redraw', async () => {
  for (const status of ['recommended', 'awaiting_outcome', 'completed']) {
    const mounted = await mount(saved(), { ...base, status });
    for (let i = 0; i < 3; i++) has(await mounted.refresh(), '去公园');
    assert.equal(mounted.calls.reads, 4); assert.equal(mounted.calls.posts, 0);
  }
});
test('identity labels require verified couple and partner membership', async () => {
  for (const identity of [{ userId: 'outsider' }, { couple: { couple_id: 'other' } }, { couple: { status: 'inactive' } }]) {
    assert.ok(!texts((await mount(saved(), base, identity)).tree).join('').includes('来自'));
  }
  assert.ok(texts((await mount(saved(), base, { userId: 'USER-B' })).tree).join('').includes('来自我的方案'));
});
test('unknown strategy preserves raw recommendation', async () => {
  const rec = saved('B', 'future_strategy'); raw((await mount(rec)).tree, rec);
});
