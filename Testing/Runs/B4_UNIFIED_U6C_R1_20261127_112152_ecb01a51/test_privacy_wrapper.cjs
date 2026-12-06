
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
