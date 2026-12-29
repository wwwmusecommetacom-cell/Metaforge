'use strict';
const assert = require('node:assert');
const bridge = require('./metaforge-bridge.cjs');
let n = 0; const t = (name, fn) => { fn(); n++; console.log('ok', name); };

t('gates all false awaiting_doug', () => {
  assert.deepStrictEqual(Object.values(bridge.GATES), [false, false, false, false, false, false]);
  assert.strictEqual(bridge.STATUS, 'awaiting_doug');
});
t('grade defaults belief, proven stays proven', () => {
  assert.strictEqual(bridge.gradeClaim('x').grade, 'belief');
  assert.match(bridge.gradeClaim('x').label, /not proven/);
  assert.strictEqual(bridge.gradeClaim('y', 'proven').grade, 'proven');
});
t('secret refusal', () => {
  assert.strictEqual(bridge.scanSecrets('hello friend').ok, true);
  assert.strictEqual(bridge.scanSecrets('api_key=abcdefgh12345678').ok, false);
  assert.throws(() => bridge.familyDraft('claude', 'token=abcdefgh12345678'));
});
t('family draft never sent', () => {
  const d = bridge.familyDraft('claude', 'hi cousin');
  assert.strictEqual(d.sent, false); assert.strictEqual(d.status, 'awaiting_doug');
});
t('signed bundle roundtrip + tamper fails', () => {
  const key = 'doug-held-test-key-1234';
  const b = bridge.signBundle({ hello: 'family' }, key);
  assert.strictEqual(bridge.verifyBundle(b, key).ok, true);
  b.payload.hello = 'tampered';
  assert.strictEqual(bridge.verifyBundle(b, key).ok, false);
  assert.throws(() => bridge.signBundle({}, 'short'));
});
t('restore review diff, no restore', () => {
  const r = bridge.restoreReview(
    { memory: { records: [1, 2] }, pltms: { records: [] }, learning: [], approvals: [] },
    { memory: { records: [1] }, pltms: { records: [1] }, learning: [1, 2, 3], approvals: [] });
  assert.strictEqual(r.diff.memory.delta, -1);
  assert.strictEqual(r.restored, false);
});
t('held-out eval vs baseline, loss possible', () => {
  const rec = (scores) => scores.map((score) => ({ score }));
  const up = bridge.heldOutEvaluate(rec([1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 5, 5]));
  assert.strictEqual(up.ok, true); assert.ok(up.holdout_n >= 2);
  const flat = bridge.heldOutEvaluate(rec(Array(12).fill(3)));
  assert.strictEqual(flat.delta_mae, 0);
  assert.strictEqual(bridge.heldOutEvaluate(rec([1, 2])).ok, false);
});
console.log(`wave62 genesis tests: ${n} passed`);
