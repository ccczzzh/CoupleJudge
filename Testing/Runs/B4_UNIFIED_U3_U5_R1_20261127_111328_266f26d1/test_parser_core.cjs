
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const ts = require(process.argv[2]);
const filename = process.argv[3];

const text = fs.readFileSync(filename, 'utf8');

const ast = ts.createSourceFile(
  filename, text, ts.ScriptTarget.Latest,
  true, ts.ScriptKind.TSX
);

const parser = ast.statements.find(
  n => ts.isFunctionDeclaration(n)
    && n.name?.text === 'readSavedRandomDisplay'
);

assert.ok(parser, 'Actual parser function missing');

const js = ts.transpileModule(parser.getText(ast), {
  compilerOptions: {
    target: ts.ScriptTarget.ES2020,
    module: ts.ModuleKind.None
  }
}).outputText;

const parse = vm.runInNewContext(
  js + '\nreadSavedRandomDisplay;',
  Object.create(null)
);

const detail = {
  option_a: 'Museum',
  option_b: 'Park'
};

const run = s => parse({
  recommendation: s
}, detail);

const prefix = '\u672c\u6b21\u968f\u673a\u62bd\u4e2d\u4e86\u65b9\u6848 B\uff1aPark';
const dot = '\u3002';
const reminder = '\u63d0\u9192\uff1a';

const tests = [
  ['positive notice', () => {
    const r = run(prefix + dot + 'Within budget.');
    assert.equal(r.side, 'B');
    assert.equal(r.optionText, 'Park');
    assert.equal(r.reminder, 'Within budget.');
  }],
  ['conflict notice', () => {
    const r = run(prefix + dot + reminder + 'Over budget.');
    assert.equal(r.reminder, 'Over budget.');
  }],
  ['multiple sentences preserved', () => {
    const notice = 'First' + dot + 'Second' + dot;
    assert.equal(run(prefix + dot + reminder + notice).reminder, notice);
  }],
  ['no notice', () => {
    assert.equal(run(prefix).reminder, null);
  }],
  ['invalid option boundary', () => {
    assert.equal(run(prefix + 'side'), null);
  }],
  ['unknown format fallback', () => {
    assert.equal(run('Unknown legacy format'), null);
  }],
  ['stored A selected', () => {
    const a = prefix.replace('B\uff1aPark', 'A\uff1aMuseum');
    assert.equal(run(a).side, 'A');
    assert.equal(run(a).optionText, 'Museum');
  }],
  ['repeat read stable', () => {
    const value = prefix + dot + 'Saved result.';
    assert.deepEqual(run(value), run(value));
  }]
];

for (const [name, fn] of tests) {
  fn();
  console.log('PASS: ' + name);
}

console.log('PARSER_CORE_PASS: ' + tests.length + '/' + tests.length);
