/**
 * BTWN Step 6.80.37 — decision-outcome revision confirmation checks.
 * Read-only with respect to the actual project: no FastAPI, SQLite, Taro device,
 * or real backend calls. Transpiles only the local submitRevision arrow function
 * and runs it in a sandbox with mocked Taro + API functions.
 *
 * Run from the CoupleJudge project root:
 *   node .\BTWN_Step6_80_37_revision_modal_check.cjs
 */
'use strict'

const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')
const assert = require('node:assert/strict')

const project = process.cwd()
const file = path.join(project, 'frontend', 'src', 'pages', 'decision-outcome', 'index.tsx')
const compilerPath = path.join(project, 'frontend', 'node_modules', 'typescript')

if (!fs.existsSync(file)) {
  console.error('未找到前端源码：' + file)
  process.exit(1)
}
if (!fs.existsSync(compilerPath)) {
  console.error('未找到 TypeScript：' + compilerPath + '\n请确认在已安装 Taro 依赖的项目根目录运行。')
  process.exit(1)
}

const ts = require(compilerPath)
const source = fs.readFileSync(file, 'utf8')
const parsed = ts.createSourceFile(file, source, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX)
let functionSource = null

function walk(node) {
  if (
    ts.isVariableDeclaration(node) &&
    ts.isIdentifier(node.name) &&
    node.name.text === 'submitRevision' &&
    node.initializer &&
    ts.isArrowFunction(node.initializer)
  ) {
    functionSource = node.initializer.getText(parsed)
  }
  ts.forEachChild(node, walk)
}
walk(parsed)
if (!functionSource) {
  throw new Error('未找到 submitRevision 函数。请核对是否使用最新决策结果页面。')
}

const js = ts.transpileModule(
  `const submitRevision = ${functionSource};`,
  { compilerOptions: { target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.None } }
).outputText

function makeContext(modalImplementation) {
  const calls = { modals: [], revisions: [], confirmations: [], refreshes: 0, toasts: [], revising: [] }
  const writeLock = { current: false }
  const decision = { option_a: '周末去公园散步', option_b: '周末在家看电影' }
  const modal = modalImplementation || (async () => ({ confirm: false }))
  const context = {
    caseId: '11111111-1111-1111-1111-111111111111',
    outcome: { final_choice: 'option_b', final_decision: '周末在家看电影', outcome_revision: 1 },
    review: { disputed_count: 1, mutually_confirmed: false },
    isReporter: true,
    revisionChoice: 'option_a',
    revisionReason: '双方讨论后决定去公园',
    revisionDetail: '',
    viewerSide: 'B',
    decision,
    writeLock,
    displayChoiceLabel: value => value === 'option_a' ? '采用另一半的方案' : '采用我的方案',
    optionText: (value, item) => value === 'option_a' ? item.option_a : item.option_b,
    Taro: {
      showModal: async options => {
        calls.modals.push(options)
        return await modal(options)
      },
      showToast: options => calls.toasts.push(options)
    },
    reviseDecisionOutcome: async (...args) => { calls.revisions.push(args) },
    submitMyOutcomeConfirmation: async (...args) => { calls.confirmations.push(args) },
    readPage: async () => { calls.refreshes += 1 },
    setRevising: value => { calls.revising.push(value) },
    setShowRevisionForm: () => {},
    setRevisionChoice: () => {},
    setRevisionReason: () => {},
    setRevisionDetail: () => {}
  }
  const submitRevision = vm.runInNewContext(`${js}\nsubmitRevision`, context, { filename: file, timeout: 3000 })
  return { submitRevision, calls, writeLock }
}

async function main() {
  {
    const { submitRevision, calls, writeLock } = makeContext(async () => ({ confirm: false }))
    await submitRevision()
    assert.equal(calls.modals.length, 1, '取消路径应展示且仅展示一个确认窗口')
    assert.equal(calls.modals[0].confirmText, '确认修订')
    assert.equal(calls.modals[0].cancelText, '再检查')
    assert.match(calls.modals[0].content, /V1\s*→\s*V2/)
    assert.match(calls.modals[0].content, /周末去公园散步/)
    assert.equal(calls.revisions.length, 0, '点击再检查绝不允许发送修订请求')
    assert.equal(calls.confirmations.length, 0, '点击再检查绝不允许提交本人确认')
    assert.equal(calls.refreshes, 0, '取消不应改变现有结果')
    assert.equal(writeLock.current, false, '取消后必须释放点击锁')
    console.log('PASS 1/3：弹窗信息正确，取消后没有任何写入调用')
  }
  {
    const { submitRevision, calls, writeLock } = makeContext(async () => ({ confirm: true }))
    await submitRevision()
    assert.equal(calls.modals.length, 1)
    assert.equal(calls.revisions.length, 1, '确认修订应恰好请求一次修订')
    assert.equal(calls.revisions[0][1], 1, '必须保持旧版本号做乐观锁')
    assert.equal(calls.revisions[0][2], 'option_a', '必须保持后台固定方案编号，不按用户视角反转')
    assert.equal(calls.confirmations.length, 1, '修订后只确认本人一次')
    assert.equal(calls.confirmations[0][1], 'confirmed')
    assert.equal(calls.refreshes, 1, '成功修订后刷新状态')
    assert.equal(writeLock.current, false)
    console.log('PASS 2/3：模拟确认后，仅调用一次修订及一次本人确认（未连接服务端）')
  }
  {
    let answerModal
    const { submitRevision, calls, writeLock } = makeContext(() => new Promise(resolve => { answerModal = resolve }))
    const first = submitRevision()
    const second = submitRevision()
    assert.equal(calls.modals.length, 1, '重复点击不应弹出第二个确认框')
    assert.equal(writeLock.current, true)
    answerModal({ confirm: false })
    await Promise.all([first, second])
    assert.equal(calls.revisions.length, 0)
    assert.equal(calls.confirmations.length, 0)
    assert.equal(writeLock.current, false)
    console.log('PASS 3/3：连续点击被锁定，取消后释放锁，无写入')
  }
  console.log('\nStep 6.80.37: 3/3 PASS（前端逻辑隔离测试；不等于真机交互验收）')
}

main().catch(error => {
  console.error('FAIL: ' + (error.stack || error.message || String(error)))
  process.exitCode = 1
})
