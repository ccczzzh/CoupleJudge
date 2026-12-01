import hashlib
import json
import os
import subprocess
from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()
CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"
FRONT = STAGE / "frontend"

PREVIOUS = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

DEPS = ROOT / "Testing/Runs/B4_9B6D_WEAPP_REAL_R1_20261126_191944_db0b1619/frontend/node_modules"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]
RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U6B_R2_" + STAMP)

RUN.mkdir(parents=True, exist_ok=False)

results = []
exit_code = 1

def record(name, status):
    results.append((name, status))

def need(condition, message):
    if not condition:
        raise RuntimeError(message)

def git(*args):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args],
        stderr=subprocess.PIPE
    ).decode("utf-8").strip()

def verify():
    expected = json.loads(
        (PREVIOUS / "SOURCE_INTEGRATED_SHA256.json").read_text(
            encoding="utf-8-sig"
        )
    )

    actual = {
        p.relative_to(STAGE).as_posix():
        hashlib.sha256(p.read_bytes()).hexdigest()
        for p in STAGE.rglob("*") if p.is_file()
    }

    need(actual == expected, "Source manifest mismatch")
    need(git("rev-parse", "HEAD") == CHECKPOINT,
         "Checkpoint mismatch")

    need(git("status", "--porcelain", "--untracked-files=no") == "",
         "Tracked working tree changed")

    return len(actual)

def replace_once(source, old, new):
    need(source.count(old) == 1, "Test adaptation anchor mismatch")
    return source.replace(old, new, 1)

def write(name, text):
    p = RUN / name
    with p.open("x", encoding="utf-8") as f:
        f.write(text)
    return p

def run_tests(name, script, expected):
    env = os.environ.copy()
    env["BTWN_FRONTEND"] = str(FRONT)
    env["BTWN_TYPESCRIPT"] = str(DEPS / "typescript")

    result = subprocess.run(
        ["node", "--test", "--test-reporter=tap", str(script)],
        cwd=RUN,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120
    )

    log = result.stdout + "\n" + result.stderr
    write(name + ".log", log)

    import re

    passed = re.findall(r"^# pass (\d+)\s*$", log, re.M)
    failed = re.findall(r"^# fail (\d+)\s*$", log, re.M)
    skipped = re.findall(r"^# skipped (\d+)\s*$", log, re.M)
    total = re.findall(r"^# tests (\d+)\s*$", log, re.M)

    count = int(passed[-1]) if passed else 0

    ok = (
        result.returncode == 0
        and count == expected
        and bool(failed) and int(failed[-1]) == 0
        and bool(skipped) and int(skipped[-1]) == 0
        and bool(total) and int(total[-1]) == expected
    )

    record(name, f"{count}/{expected} " + ("PASS" if ok else "FAIL"))
    need(ok, name + " regression failed")

try:
    count = verify()
    record("SOURCE_MANIFEST_BEFORE", f"{count}/{count} PASS")
    record("CHECKPOINT", "PASS")

    need((DEPS / "typescript/package.json").is_file(),
         "TypeScript dependency missing")

    # Load actual privacy modules, without network access.
    write("privacy-loader.cjs", r"""
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require(process.env.BTWN_TYPESCRIPT);

module.exports = function loadPrivacy() {
  const cache = new Map();

  function load(name) {
    if (cache.has(name)) return cache.get(name);

    const filename = path.join(
      process.env.BTWN_FRONTEND,
      'src/services',
      name + '.ts'
    );

    const code = ts.transpileModule(
      fs.readFileSync(filename, 'utf8'),
      {
        compilerOptions: {
          target: ts.ScriptTarget.ES2020,
          module: ts.ModuleKind.CommonJS
        }
      }
    ).outputText;

    const mod = { exports: {} };

    vm.runInNewContext(code, {
      module: mod,
      exports: mod.exports,
      require: dependency => {
        if (dependency === './relationship-privacy') {
          return load('relationship-privacy');
        }
        throw Error('Unexpected dependency: ' + dependency);
      }
    }, { filename, timeout: 5000 });

    cache.set(name, mod.exports);

    return mod.exports;
  }

  return {
    ...load('relationship-privacy'),
    ...load('page-privacy')
  };
};
""")

    # Adapt the original 15 tests to the B4 page.
    source = git(
        "show",
        CHECKPOINT + ":frontend/tests/test_saved_random_display.cjs"
    )

    source = replace_once(
        source,
        "const ts = require('typescript');",
        """const ts = require(process.env.BTWN_TYPESCRIPT);
const loadPrivacy = require('./privacy-loader.cjs');"""
    )

    source = replace_once(
        source,
        "path.join(__dirname, '../src/pages/decision-recommendation/index.tsx')",
        "path.join(process.env.BTWN_FRONTEND, 'src/pages/decision-recommendation/index.tsx')"
    )

    source = replace_once(
        source,
        "let cursor = 0, show;",
        """let cursor = 0, show;
  const {relationshipPrivacy, PagePrivacyLease} = loadPrivacy();
  relationshipPrivacy.setSession('synthetic-session');
  let guard = new PagePrivacyLease();"""
    )

    source = replace_once(
        source,
        "react: { useState: hook, useRef: value => hook({ current: value })[0] },",
        """react: {
      useState: hook,
      useRef: value => hook({ current: value })[0],
      useEffect: fn => { show = fn; }
    },
    '../../components/privacy-page': {
      privacyPage: component => component
    },"""
    )

    source = replace_once(
        source,
        "return module.exports.default();",
        "return module.exports.default({guard});"
    )

    source = replace_once(
        source,
        "async function refresh() { render(); show(); await new Promise(resolve => setImmediate(resolve)); return render(); }",
        """async function refresh() {
    guard.close();
    guard = new PagePrivacyLease();
    state.length = 0;
    render();
    show();
    await new Promise(resolve => setImmediate(resolve));
    return render();
  }"""
    )

    page_test = write(
        "test_b4_saved_random_display.cjs", source
    )

    record("PAGE_TEST_ADAPTATION", "PASS")

    run_tests("PAGE_REGRESSION", page_test, 15)

    # Exercise actual privacy lease and relationship code.
    privacy_test = write("test_b4_privacy_lease.cjs", r"""
'use strict';

const { test } = require('node:test');
const assert = require('node:assert/strict');
const loadPrivacy = require('./privacy-loader.cjs');

function setup() {
  const m = loadPrivacy();
  const privacy = m.relationshipPrivacy;

  privacy.setSession('synthetic-session-a');

  const relation = {
    coupleId: '11111111-1111-4111-8111-111111111111',
    version: 1,
    status: 'active'
  };

  assert.equal(
    privacy.observe(privacy.beginProbe(), relation),
    true
  );

  return {
    privacy,
    relation,
    Lease: m.PagePrivacyLease,
    lease: new m.PagePrivacyLease()
  };
}

function deferred() {
  let resolve;
  const promise = new Promise(r => { resolve = r; });
  return {promise, resolve};
}

test('valid lease returns current response', async () => {
  const {lease} = setup();
  assert.equal(await lease.run(() => 'current'), 'current');
});

test('closed lease rejects before starting work', async () => {
  const {lease} = setup();
  let calls = 0;

  lease.close();

  await assert.rejects(
    lease.run(() => { calls++; return 'old'; })
  );

  assert.equal(calls, 0);
});

test('closed page rejects delayed response', async () => {
  const {lease} = setup();
  const d = deferred();
  const pending = lease.run(() => d.promise);
  const check = assert.rejects(pending);

  lease.close();
  d.resolve('old-private-content');

  await check;
});

test('logout rejects delayed response', async () => {
  const {privacy, lease} = setup();
  const d = deferred();
  const pending = lease.run(() => d.promise);
  const check = assert.rejects(pending);

  privacy.setSession('');
  d.resolve('old-private-content');

  await check;
});

test('account switch rejects delayed response', async () => {
  const {privacy, lease} = setup();
  const d = deferred();
  const pending = lease.run(() => d.promise);
  const check = assert.rejects(pending);

  privacy.setSession('synthetic-session-b');
  d.resolve('old-private-content');

  await check;
});

test('relationship invalidation rejects delayed response', async () => {
  const {privacy, lease} = setup();
  const d = deferred();
  const pending = lease.run(() => d.promise);
  const check = assert.rejects(pending);

  privacy.invalidate();
  d.resolve('old-private-content');

  await check;
});

test('relationship revision invalidates old lease', async () => {
  const {privacy, relation, lease, Lease} = setup();

  assert.equal(
    privacy.observe(
      privacy.beginProbe(),
      {...relation, version: 2}
    ),
    true
  );

  assert.equal(lease.current(), false);
  await assert.rejects(lease.run(() => 'old'));

  const fresh = new Lease();
  assert.equal(await fresh.run(() => 'new'), 'new');
});

test('stale lease suppresses UI side effects', () => {
  const {lease} = setup();
  let calls = 0;

  lease.fire(() => { calls++; });
  assert.equal(calls, 1);

  lease.close();

  lease.fire(() => { calls++; });
  lease.fire(() => { calls++; });

  assert.equal(calls, 1);
});
""")

    run_tests("PRIVACY_LEASE_REGRESSION", privacy_test, 8)

    exit_code = 0

except Exception as error:
    record("ERROR", str(error))

finally:
    try:
        count = verify()
        record("SOURCE_MANIFEST_AFTER", f"{count}/{count} PASS")
        record("CHECKPOINT_UNCHANGED", "PASS")
    except Exception as error:
        record("FINAL_INTEGRITY", "FAIL: " + str(error))
        exit_code = 1

    record("REAL_PRIVACY_WRAPPER_TEST", "PENDING")
    record("FULL_API_SECURITY_REGRESSION", "PENDING")
    record("BUILD_EXECUTED", "NO")
    record("DATABASE_ACCESSED", "NO")
    record("RELEASE_GATE", "V1_NO_GO")

    record(
        "U6B_STATUS",
        "PASS" if exit_code == 0 else "FAIL"
    )

    record("EXIT_CODE", str(exit_code))
    record("EVIDENCE_PATH", str(RUN))

    report = "\n".join(
        ["===== BTWN U6B R2 FINAL REPORT ====="]
        + [f"{name}: {status}" for name, status in results]
        + ["===== END FINAL REPORT ====="]
    )

    write("FINAL_REPORT.txt", report)

    print(report, flush=True)

raise SystemExit(exit_code)

