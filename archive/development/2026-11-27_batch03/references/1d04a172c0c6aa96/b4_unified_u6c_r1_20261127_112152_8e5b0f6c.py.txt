import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

STAGE = ROOT / "Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1"

FRONT = STAGE / "frontend"

BASE = ROOT / "Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1"

PREVIOUS = ROOT / "Testing/Runs/B4_UNIFIED_U6B_R2_20261127_112042_50e766d7"

DEPS = ROOT / "Testing/Runs/B4_9B6D_WEAPP_REAL_R1_20261126_191944_db0b1619/frontend/node_modules"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U6C_R1_" + STAMP)

RUN.mkdir(parents=True, exist_ok=False)

results = []
exit_code = 1

def record(name, status):
    results.append((name, status))

def need(condition, message):
    if not condition:
        raise RuntimeError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def git(*args):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args],
        stderr=subprocess.PIPE
    ).decode("utf-8").strip()

def verify():
    expected = json.loads(
        (BASE / "SOURCE_INTEGRATED_SHA256.json").read_text(
            encoding="utf-8-sig"
        )
    )

    actual = {
        p.relative_to(STAGE).as_posix(): sha(p)
        for p in STAGE.rglob("*")
        if p.is_file()
    }

    need(actual == expected, "Source manifest mismatch")

    need(git("rev-parse", "HEAD") == CHECKPOINT,
         "Checkpoint mismatch")

    need(
        git("status", "--porcelain", "--untracked-files=no") == "",
        "Tracked working tree changed"
    )

    return len(actual)

def write(name, text):
    p = RUN / name

    with p.open("x", encoding="utf-8") as f:
        f.write(text)

    return p

try:
    count = verify()
    record("SOURCE_MANIFEST_BEFORE", f"{count}/{count} PASS")
    record("CHECKPOINT", "PASS")

    previous_report = (
        PREVIOUS / "FINAL_REPORT.txt"
    ).read_text(encoding="utf-8-sig")

    need(
        "PRIVACY_LEASE_REGRESSION: 8/8 PASS" in previous_report
        and "U6B_STATUS: PASS" in previous_report,
        "Previous privacy regression evidence missing"
    )

    record("PREVIOUS_U6B_GATE", "PASS")

    loader_source = PREVIOUS / "privacy-loader.cjs"
    loader_hash = sha(loader_source)

    loader = write(
        "privacy-loader.cjs",
        loader_source.read_text(encoding="utf-8-sig")
    )

    record("PRIVACY_LOADER_SOURCE_SHA256", loader_hash)

    test = write("test_privacy_wrapper.cjs", r"""
'use strict';

const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const ts = require(process.env.BTWN_TYPESCRIPT);
const loadPrivacy = require('./privacy-loader.cjs');

function deferred() {
  let resolve;
  const promise = new Promise(r => { resolve = r; });
  return {promise, resolve};
}

function mount() {
  const privacyModules = loadPrivacy();
  const privacy = privacyModules.relationshipPrivacy;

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

  let cursor = 0;
  let layout;
  let cleanup;
  let hide;
  let show;
  let mounted = true;
  let writes = 0;

  const hooks = [];

  function slot(initial) {
    const index = cursor++;

    if (!(index in hooks)) {
      hooks[index] = typeof initial === 'function'
        ? initial()
        : initial;
    }

    return index;
  }

  const react = {
    useRef(value) {
      return hooks[slot({current: value})];
    },

    useState(initial) {
      const i = slot(initial);

      return [
        hooks[i],
        value => {
          assert.ok(mounted, 'State update after wrapper unmount');
          writes++;

          hooks[i] = typeof value === 'function'
            ? value(hooks[i])
            : value;
        }
      ];
    },

    useLayoutEffect(fn) {
      if (!layout) layout = fn;
    }
  };

  const jsx = (type, props, key) => ({
    type, props, key
  });

  const imports = {
    react,

    'react/jsx-runtime': {
      jsx,
      jsxs: jsx
    },

    '@tarojs/taro': {
      useDidHide(fn) { hide = fn; },
      useDidShow(fn) { show = fn; }
    },

    '@tarojs/components': {
      View: 'View',
      Text: 'Text',
      Button: 'Button'
    },

    '../services/relationship-privacy': {
      relationshipPrivacy: privacy
    },

    '../services/page-privacy': {
      PagePrivacyLease: privacyModules.PagePrivacyLease
    }
  };

  const filename = path.join(
    process.env.BTWN_FRONTEND,
    'src/components/privacy-page.tsx'
  );

  const compiled = ts.transpileModule(
    fs.readFileSync(filename, 'utf8'),
    {
      compilerOptions: {
        target: ts.ScriptTarget.ES2020,
        module: ts.ModuleKind.CommonJS,
        jsx: ts.JsxEmit.ReactJSX
      },
      reportDiagnostics: true
    }
  );

  const errors = (compiled.diagnostics || []).filter(
    d => d.category === ts.DiagnosticCategory.Error
  );

  assert.equal(errors.length, 0);

  const mod = {exports: {}};

  vm.runInNewContext(compiled.outputText, {
    module: mod,
    exports: mod.exports,
    require(name) {
      assert.ok(name in imports, 'Unexpected import: ' + name);
      return imports[name];
    }
  }, {filename, timeout: 5000});

  // Sentinel child lets us inspect the real wrapper's lease and key.
  // It does not emulate a real WeChat page.
  function Content() {}

  const Protected = mod.exports.privacyPage(Content);

  function render() {
    cursor = 0;
    return Protected();
  }

  render();

  assert.equal(typeof layout, 'function');

  cleanup = layout();

  assert.equal(typeof cleanup, 'function');

  function child() {
    const tree = render();

    assert.equal(tree.type, Content);
    assert.ok(tree.props.guard.current());

    return tree;
  }

  function fallback() {
    const tree = render();

    assert.equal(tree.type, 'View');
    assert.notEqual(tree.type, Content);

    return tree;
  }

  return {
    privacy,
    relation,
    child,
    fallback,
    render,

    hide() {
      hide();
      return render();
    },

    show() {
      show();
      return render();
    },

    writes() {
      return writes;
    },

    unmount() {
      cleanup();
      mounted = false;
    }
  };
}

async function rejectOldResponse(guard, invalidate) {
  const d = deferred();

  const pending = guard.run(() => d.promise);

  const rejected = assert.rejects(pending);

  invalidate();

  d.resolve('synthetic-old-private-content');

  await rejected;

  assert.equal(guard.current(), false);

  let effects = 0;

  guard.fire(() => { effects++; });

  assert.equal(effects, 0);
}

test('initial wrapper provides a current lease', () => {
  const app = mount();

  const child = app.child();

  assert.ok(child.props.guard.current());
  assert.ok(child.key);

  app.unmount();
});

test('hide closes the lease and removes protected child', async () => {
  const app = mount();

  const old = app.child();

  await rejectOldResponse(
    old.props.guard,
    () => app.hide()
  );

  app.fallback();

  app.unmount();
});

test('show creates a fresh lease and unique child key', () => {
  const app = mount();
  const old = app.child();

  app.hide();
  app.show();

  const fresh = app.child();

  assert.notEqual(fresh.props.guard, old.props.guard);
  assert.notEqual(fresh.key, old.key);
  assert.equal(old.props.guard.current(), false);

  app.unmount();
});

test('unmount rejects pending response and unsubscribes', async () => {
  const app = mount();
  const old = app.child();

  await rejectOldResponse(
    old.props.guard,
    () => app.unmount()
  );

  const before = app.writes();

  app.privacy.invalidate();

  assert.equal(app.writes(), before);
});

test('logout invalidates the old protected child lease', async () => {
  const app = mount();
  const old = app.child();

  await rejectOldResponse(
    old.props.guard,
    () => app.privacy.setSession('')
  );

  assert.notEqual(app.render().key, old.key);

  app.unmount();
});

test('account switch rejects old account response', async () => {
  const app = mount();
  const old = app.child();

  await rejectOldResponse(
    old.props.guard,
    () => app.privacy.setSession('synthetic-session-b')
  );

  assert.notEqual(app.child().key, old.key);

  app.unmount();
});

test('relationship invalidation rejects old response', async () => {
  const app = mount();
  const old = app.child();

  await rejectOldResponse(
    old.props.guard,
    () => app.privacy.invalidate()
  );

  assert.notEqual(app.render().key, old.key);

  app.unmount();
});

test('relationship version change remounts protected child', async () => {
  const app = mount();
  const old = app.child();

  await rejectOldResponse(
    old.props.guard,
    () => {
      assert.equal(
        app.privacy.observe(
          app.privacy.beginProbe(),
          {...app.relation, version: 2}
        ),
        true
      );
    }
  );

  assert.notEqual(app.child().key, old.key);

  app.unmount();
});

test('relationship changes while hidden do not reopen child', () => {
  const app = mount();
  const old = app.child();

  app.hide();

  app.privacy.invalidate();

  app.fallback();

  assert.equal(old.props.guard.current(), false);

  app.show();

  assert.notEqual(app.child().key, old.key);

  app.unmount();
});

test('repeated unknown relationship avoids automatic remount', () => {
  const app = mount();

  app.privacy.invalidate();
  const old = app.child();

  app.privacy.invalidate();

  app.fallback();

  assert.equal(old.props.guard.current(), false);

  // Explicit user action may retry the protected view.
  const tree = app.fallback();

  function findButton(node) {
    if (!node || typeof node !== 'object') return null;

    if (Array.isArray(node)) {
      for (const item of node) {
        const found = findButton(item);
        if (found) return found;
      }
      return null;
    }

    if (node.type === 'Button') return node;

    return findButton(node.props?.children);
  }

  const button = findButton(tree);

  assert.ok(button);
  assert.equal(typeof button.props.onClick, 'function');

  button.props.onClick();

  assert.notEqual(app.child().key, old.key);

  app.unmount();
});
""")

    env = os.environ.copy()

    env["BTWN_FRONTEND"] = str(FRONT)
    env["BTWN_TYPESCRIPT"] = str(DEPS / "typescript")

    result = subprocess.run(
        [
            "node",
            "--test",
            "--test-reporter=tap",
            str(test)
        ],
        cwd=RUN,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120
    )

    log = result.stdout + "\n" + result.stderr

    write("PRIVACY_WRAPPER_REGRESSION.log", log)

    def count_of(name):
        matches = re.findall(
            rf"^# {name} (\d+)\s*$",
            log,
            re.M
        )

        return int(matches[-1]) if matches else -1

    total = count_of("tests")
    passed = count_of("pass")
    failed = count_of("fail")
    skipped = count_of("skipped")
    cancelled = count_of("cancelled")
    todo = count_of("todo")

    ok = (
        result.returncode == 0
        and total == 10
        and passed == 10
        and failed == 0
        and skipped == 0
        and cancelled == 0
        and todo == 0
    )

    record(
        "PRIVACY_WRAPPER_REGRESSION",
        f"{passed}/10 " + ("PASS" if ok else "FAIL")
    )

    record("TEST_REPORTER", "TAP")
    record("NODE_TEST_EXIT", str(result.returncode))
    record("FAILED", str(failed))
    record("SKIPPED", str(skipped))
    record("CANCELLED", str(cancelled))
    record("TODO", str(todo))

    if not ok:
        errors = [
            line for line in log.splitlines()
            if re.search(
                r"not ok|error:|Error:|ERR_|failureType",
                line
            )
        ]

        for i, line in enumerate(errors[:10], 1):
            record(f"ERROR_DETAIL_{i}", line.strip())

    need(ok, "Privacy wrapper regression failed")

    need(
        sha(loader_source) == loader_hash,
        "Previous privacy loader changed"
    )

    record("PREVIOUS_TEST_ASSET_UNCHANGED", "PASS")

    exit_code = 0

except Exception as error:
    record("ERROR", str(error))

finally:
    try:
        count = verify()

        record(
            "SOURCE_MANIFEST_AFTER",
            f"{count}/{count} PASS"
        )

        record("CHECKPOINT_UNCHANGED", "PASS")

    except Exception as error:
        record("FINAL_INTEGRITY", "FAIL: " + str(error))
        exit_code = 1

    record("ACTUAL_WRAPPER_SOURCE_TESTED", "YES")
    record("REACT_HOOKS", "SIMULATED")
    record("LIVE_WECHAT_LIFECYCLE", "PENDING")
    record("FULL_PAGE_WRAPPER_INTEGRATION", "PENDING")
    record("API_SECURITY_REGRESSION", "PENDING")
    record("BUILD_EXECUTED", "NO")
    record("DATABASE_ACCESSED", "NO")
    record("RELEASE_GATE", "V1_NO_GO")

    record(
        "U6C_STATUS",
        "PASS" if exit_code == 0 else "FAIL"
    )

    record("EXIT_CODE", str(exit_code))
    record("EVIDENCE_PATH", str(RUN))

    report = "\n".join(
        ["===== BTWN U6C FINAL REPORT ====="]
        + [f"{key}: {value}" for key, value in results]
        + ["===== END FINAL REPORT ====="]
    )

    write("FINAL_REPORT.txt", report)

    print(report, flush=True)

raise SystemExit(exit_code)
