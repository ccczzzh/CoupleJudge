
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
