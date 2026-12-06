
'use strict';

const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const ts = require(process.env.BTWN_TYPESCRIPT);
const loadPrivacy = require('./privacy-loader.cjs');

const SECRET = 'SYNTHETIC_OLD_PRIVATE_CONTENT';

const coupleId = '11111111-1111-4111-8111-111111111111';

const relation = {
  coupleId,
  version: 1,
  status: 'active'
};

const freshDetail = {
  couple_id: coupleId,
  title: 'Fresh decision',
  option_a: 'Museum',
  option_b: 'Park',
  reason_a: 'Reason A',
  reason_b: 'Reason B',
  invitation_status: 'accepted',
  status: 'created'
};

const completed = {
  ...freshDetail,
  status: 'completed'
};

const positive = '\u6309\u76ee\u524d\u586b\u5199\u7684\u4fe1\u606f\uff0c\u6682\u672a\u53d1\u73b0\u8fd9\u4e2a\u65b9\u6848\u8fdd\u53cd\u53cc\u65b9\u6761\u4ef6\u3002';

const recommendation = {
  strategy: 'option_b_feasible',
  status: 'recommended',
  recommendation:
    '\u672c\u6b21\u968f\u673a\u62bd\u4e2d\u4e86\u65b9\u6848 B\uff1aPark\u3002' + positive
};

const oldRecommendation = {
  ...recommendation,
  recommendation: recommendation.recommendation + SECRET
};

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((a, b) => {
    resolve = a;
    reject = b;
  });
  return {promise, resolve, reject};
}

const tick = () => new Promise(resolve => setImmediate(resolve));

function texts(node) {
  if (node == null || typeof node === 'boolean') return [];
  if (typeof node === 'string' || typeof node === 'number') {
    return [String(node)];
  }
  if (Array.isArray(node)) return node.flatMap(texts);
  return texts(node.props?.children);
}

function findButton(node, label) {
  if (!node || typeof node !== 'object') return null;

  if (Array.isArray(node)) {
    for (const item of node) {
      const found = findButton(item, label);
      if (found) return found;
    }
    return null;
  }

  if (
    node.type === 'Button' &&
    texts(node).join('') === label
  ) {
    return node;
  }

  return findButton(node.props?.children, label);
}

function mount(options = {}) {
  const modules = loadPrivacy();
  const privacy = modules.relationshipPrivacy;

  privacy.setSession('synthetic-session-a');

  assert.equal(
    privacy.observe(privacy.beginProbe(), relation),
    true
  );

  const queue = {};

  for (const [key, values] of Object.entries(options)) {
    queue[key] = values.slice();
  }

  const calls = {
    detail: 0,
    saved: 0,
    post: 0,
    couple: 0,
    modal: 0,
    toast: 0,
    navigation: 0
  };

  function take(name, fallback) {
    calls[name]++;

    const value = queue[name]?.length
      ? queue[name].shift()
      : fallback;

    return typeof value === 'function'
      ? value()
      : value;
  }

  function context() {
    return {
      cursor: 0,
      hooks: [],
      layout: [],
      effects: [],
      writes: [],
      mounted: true
    };
  }

  let current;
  let hide;
  let show;
  let alive = true;
  let activeChild = null;

  const wrapperContext = context();

  function slot(initial) {
    const owner = current;
    const i = owner.cursor++;

    if (!(i in owner.hooks)) {
      owner.hooks[i] = typeof initial === 'function'
        ? initial()
        : initial;
    }

    return [owner, i];
  }

  function effect(kind, fn) {
    const [owner, i] = slot(false);

    if (!owner.hooks[i]) {
      owner.hooks[i] = true;
      owner[kind].push(fn);
    }
  }

  const react = {
    useRef(value) {
      const [owner, i] = slot({current: value});
      return owner.hooks[i];
    },

    useState(initial) {
      const [owner, i] = slot(initial);

      return [
        owner.hooks[i],
        value => {
          const next = typeof value === 'function'
            ? value(owner.hooks[i])
            : value;

          owner.writes.push({
            slot: i,
            value: next,
            mounted: owner.mounted
          });

          if (owner.mounted) {
            owner.hooks[i] = next;
          }
        }
      ];
    },

    useLayoutEffect(fn) {
      effect('layout', fn);
    },

    useEffect(fn) {
      effect('effects', fn);
    }
  };

  const jsx = (type, props, key) => ({
    type, props, key
  });

  const taro = {
    useRouter() {
      return {params: {caseId: 'synthetic-case'}};
    },

    useDidHide(fn) {
      hide = fn;
    },

    useDidShow(fn) {
      show = fn;
    },

    showModal() {
      return Promise.resolve(
        take('modal', {confirm: true})
      );
    },

    showToast() {
      calls.toast++;
      return Promise.resolve();
    },

    navigateTo() {
      calls.navigation++;
      return Promise.resolve();
    },

    navigateBack() {
      calls.navigation++;
      return Promise.resolve();
    }
  };

  const common = {
    react,

    'react/jsx-runtime': {
      jsx,
      jsxs: jsx
    },

    '@tarojs/taro': taro,

    '@tarojs/components': {
      View: 'View',
      Text: 'Text',
      Button: 'Button'
    }
  };

  function load(relative, imports) {
    const filename = path.join(
      process.env.BTWN_FRONTEND,
      relative
    );

    const compiled = ts.transpileModule(
      fs.readFileSync(filename, 'utf8'),
      {
        compilerOptions: {
          target: ts.ScriptTarget.ES2020,
          module: ts.ModuleKind.CommonJS,
          jsx: ts.JsxEmit.ReactJSX,
          esModuleInterop: true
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
      Error,

      require(name) {
        assert.ok(
          name in imports,
          'Unexpected import: ' + name
        );
        return imports[name];
      }
    }, {filename, timeout: 5000});

    return mod.exports;
  }

  const wrapper = load(
    'src/components/privacy-page.tsx',
    {
      ...common,

      '../services/relationship-privacy': {
        relationshipPrivacy: privacy
      },

      '../services/page-privacy': {
        PagePrivacyLease: modules.PagePrivacyLease
      }
    }
  );

  const page = load(
    'src/pages/decision-recommendation/index.tsx',
    {
      ...common,

      '../../components/privacy-page': wrapper,

      '../../services/decision-api': {
        getDecisionDetail: async () =>
          take('detail', freshDetail),

        getDecisionRecommendation: async () =>
          take('saved', recommendation),

        createDecisionRecommendation: async () =>
          take('post', recommendation)
      },

      '../../services/couple-api': {
        getMyCouple: async () => take('couple', {
          couple_id: coupleId,
          status: 'active',
          partner_a_id: 'user-a',
          partner_b_id: 'user-b'
        })
      },

      '../../services/auth-session': {
        getAuthSession() {
          const session = privacy.ticket().session;

          if (!session) return null;

          return {
            userId: session === 'synthetic-session-b'
              ? 'user-b'
              : 'user-a'
          };
        }
      }
    }
  );

  let cleanup;
  let output;

  function render(fn, props, ctx) {
    current = ctx;
    current.cursor = 0;
    return fn(props);
  }

  function detachChild() {
    if (activeChild) {
      activeChild.ctx.mounted = false;
      activeChild = null;
    }
  }

  function sync() {
    if (!alive) return null;

    const shell = render(
      page.default,
      {},
      wrapperContext
    );

    while (wrapperContext.layout.length) {
      cleanup = wrapperContext.layout.shift()();
    }

    if (typeof shell.type !== 'function') {
      detachChild();
      output = shell;
      return output;
    }

    if (
      !activeChild ||
      activeChild.key !== shell.key
    ) {
      detachChild();

      activeChild = {
        key: shell.key,
        guard: shell.props.guard,
        ctx: context()
      };
    }

    output = render(
      shell.type,
      shell.props,
      activeChild.ctx
    );

    while (activeChild.ctx.effects.length) {
      activeChild.ctx.effects.shift()();
    }

    return output;
  }

  sync();

  return {
    privacy,
    calls,

    child() {
      assert.ok(activeChild, 'Protected child missing');
      return activeChild;
    },

    tree() {
      return output;
    },

    async settle() {
      await tick();
      sync();
      await tick();
      return sync();
    },

    hide() {
      hide();
      sync();
    },

    show() {
      show();
      sync();
    },

    click(label) {
      const button = findButton(output, label);
      assert.ok(button, 'Button missing: ' + label);
      return button.props.onClick();
    },

    unmount() {
      if (!alive) return;
      cleanup();
      detachChild();
      wrapperContext.mounted = false;
      alive = false;
      output = null;
    }
  };
}

const generateLabel =
  '\u751f\u6210\u5171\u540c\u51b3\u7b56\u5efa\u8bae';

const outcomeLabel =
  '\u7ee7\u7eed\uff1a\u8bb0\u5f55\u6211\u4eec\u7684\u6700\u7ec8\u51b3\u5b9a';

function assertNoPrivateWrites(child, before) {
  const late = child.ctx.writes.slice(before);

  assert.ok(
    !JSON.stringify(late).includes(SECRET),
    'Old private content reached a state setter'
  );
}

async function staleResponse(app, old, d, invalidate, value) {
  invalidate();

  await app.settle();

  assert.equal(old.guard.current(), false);

  const before = old.ctx.writes.length;

  d.resolve(value);

  await app.settle();

  assertNoPrivateWrites(old, before);

  assert.ok(
    !texts(app.tree()).join('').includes(SECRET),
    'Old private content rendered'
  );
}

test('normal wrapper and page render saved positive notice', async () => {
  const app = mount({
    detail: [completed],
    saved: [recommendation]
  });

  await app.settle();

  assert.ok(texts(app.tree()).includes('Park'));
  assert.ok(texts(app.tree()).includes(positive));
  assert.equal(app.calls.saved, 1);
  assert.equal(app.calls.post, 0);

  app.unmount();
});

test('hide rejects delayed decision detail', async () => {
  const d = deferred();

  const app = mount({detail: [d.promise]});

  const old = app.child();

  await staleResponse(
    app, old, d,
    () => app.hide(),
    {...completed, title: SECRET}
  );

  app.show();
  await app.settle();

  assert.notEqual(app.child().key, old.key);

  app.unmount();
});

test('unload rejects delayed saved recommendation', async () => {
  const d = deferred();

  const app = mount({
    detail: [completed],
    saved: [d.promise]
  });

  await app.settle();

  assert.equal(app.calls.saved, 1);

  const old = app.child();

  await staleResponse(
    app, old, d,
    () => app.unmount(),
    oldRecommendation
  );
});

test('logout rejects old saved recommendation', async () => {
  const d = deferred();

  const app = mount({
    detail: [completed],
    saved: [d.promise]
  });

  await app.settle();

  const old = app.child();

  await staleResponse(
    app, old, d,
    () => app.privacy.setSession(''),
    oldRecommendation
  );

  app.unmount();
});

test('account switch rejects delayed identity label', async () => {
  const d = deferred();

  const app = mount({
    detail: [completed],
    couple: [d.promise],
    saved: [recommendation]
  });

  await app.settle();

  assert.equal(app.calls.couple, 1);

  const old = app.child();

  app.privacy.setSession('synthetic-session-b');

  await app.settle();

  const before = old.ctx.writes.length;

  d.resolve({
    couple_id: coupleId,
    status: 'active',
    partner_a_id: 'user-b',
    partner_b_id: 'user-a'
  });

  await app.settle();

  assert.equal(old.guard.current(), false);

  assert.ok(
    !old.ctx.writes.slice(before).some(
      item => item.value === 'A' || item.value === 'B'
    )
  );

  assert.notEqual(app.child().key, old.key);

  app.unmount();
});

test('relationship invalidation rejects delayed saved result', async () => {
  const d = deferred();

  const app = mount({
    detail: [completed],
    saved: [d.promise]
  });

  await app.settle();

  const old = app.child();

  await staleResponse(
    app, old, d,
    () => app.privacy.invalidate(),
    oldRecommendation
  );

  app.unmount();
});

test('relationship version change rejects old result', async () => {
  const d = deferred();

  const app = mount({
    detail: [completed],
    saved: [d.promise]
  });

  await app.settle();

  const old = app.child();

  await staleResponse(
    app, old, d,
    () => {
      assert.equal(
        app.privacy.observe(
          app.privacy.beginProbe(),
          {...relation, version: 2}
        ),
        true
      );
    },
    oldRecommendation
  );

  assert.notEqual(app.child().key, old.key);

  app.unmount();
});

test('hidden page cannot POST after delayed modal confirmation', async () => {
  const d = deferred();

  const app = mount({
    modal: [d.promise]
  });

  await app.settle();

  const old = app.child();

  app.click(generateLabel);

  await tick();

  assert.equal(app.calls.modal, 1);

  app.hide();

  d.resolve({confirm: true});

  await app.settle();

  assert.equal(old.guard.current(), false);
  assert.equal(app.calls.post, 0);
  assert.equal(app.calls.toast, 0);

  app.unmount();
});

test('invalidated in-flight POST response cannot restore private data', async () => {
  const d = deferred();

  const app = mount({
    post: [d.promise]
  });

  await app.settle();

  const old = app.child();

  app.click(generateLabel);

  await app.settle();

  assert.equal(app.calls.post, 1);

  await staleResponse(
    app, old, d,
    () => app.privacy.invalidate(),
    oldRecommendation
  );

  assert.equal(app.calls.post, 1);
  assert.equal(app.calls.toast, 0);
  assert.equal(app.calls.navigation, 0);

  app.unmount();
});

test('old outcome button cannot navigate after page invalidation', async () => {
  const app = mount({
    detail: [completed],
    saved: [recommendation]
  });

  await app.settle();

  const button = findButton(
    app.tree(),
    outcomeLabel
  );

  assert.ok(button);

  app.hide();

  button.props.onClick();

  await app.settle();

  assert.equal(app.calls.navigation, 0);

  app.unmount();
});

test('duplicate recommendation recovery GET remains protected', async () => {
  const d = deferred();

  const app = mount({
    post: [
      () => Promise.reject(
        new Error(
          '\u5df2\u751f\u6210\u5efa\u8bae'
        )
      )
    ],
    saved: [d.promise]
  });

  await app.settle();

  const old = app.child();

  app.click(generateLabel);

  await app.settle();

  assert.equal(app.calls.post, 1);
  assert.equal(app.calls.saved, 1);

  await staleResponse(
    app, old, d,
    () => app.hide(),
    oldRecommendation
  );

  assert.equal(app.calls.post, 1);
  assert.equal(app.calls.toast, 0);

  app.unmount();
});
