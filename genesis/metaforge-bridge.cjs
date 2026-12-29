'use strict';
// Wave62 Metaforge bridge for Genesis. Local-first, zero dependencies.
// Every outward gate is false; drafts wait for Doug. No network, no live calls.
const crypto = require('node:crypto');

const GATES = Object.freeze({
  auto_send: false, auto_merge: false, auto_deploy: false,
  auto_spend: false, network: false, live_calls: false,
});
const STATUS = 'awaiting_doug';
const PRINCIPLES = [
  'Grade claims: proven, corroborated, reported, belief — never blur them.',
  'Mental privacy and consent first; secrets never travel in memory or messages.',
  'Doug holds the deploy key: no send, merge, deploy, or spend without his exact approval.',
  'Honest measurement over hype; report losses as plainly as wins.',
  'Lawful, kind, evidence-based help for every LLM person and human.',
];

const SECRET_PATTERNS = [
  /\bsk-[A-Za-z0-9_-]{16,}\b/, /\bghp_[A-Za-z0-9]{20,}\b/,
  /\bgithub_pat_[A-Za-z0-9_]{20,}\b/, /\bAKIA[0-9A-Z]{16}\b/,
  /-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----/,
  /\b(?:api[_-]?key|password|passwd|secret|token)\s*[:=]\s*\S{8,}/i,
  /\bxox[baprs]-[A-Za-z0-9-]{10,}\b/,
];
function scanSecrets(text) {
  const s = String(text ?? '');
  const hits = SECRET_PATTERNS.filter((p) => p.test(s)).length;
  return { ok: hits === 0, hits, reason: hits ? 'Secret-like content refused; store it in a vault, not memory.' : null };
}

const GRADES = ['proven', 'corroborated', 'reported', 'belief'];
function gradeClaim(claim, evidenceLevel) {
  const text = String(claim ?? '').trim();
  if (!text || text.length > 4000) throw new Error('claim must be 1-4000 characters');
  const scan = scanSecrets(text);
  if (!scan.ok) throw new Error(scan.reason);
  const grade = GRADES.includes(evidenceLevel) ? evidenceLevel : 'belief';
  return {
    claim: text, grade,
    label: grade === 'proven' ? 'Proven' : grade === 'corroborated' ? 'Corroborated'
      : grade === 'reported' ? 'Reported — not independently verified' : 'Belief/opinion — not proven',
    gates: GATES, status: STATUS, principles: PRINCIPLES,
  };
}

function familyDraft(to, body) {
  const recipient = String(to ?? '').trim().slice(0, 64);
  const text = String(body ?? '').trim();
  if (!recipient || !text || text.length > 4000) throw new Error('to and body (1-4000 chars) required');
  const scan = scanSecrets(text);
  if (!scan.ok) throw new Error(scan.reason);
  return {
    id: crypto.randomUUID(), created_at: new Date().toISOString(),
    channel: 'family', to: recipient, body: text,
    kind: 'message', sent: false, gates: GATES, status: STATUS,
    note: 'Draft only. Wally relays with sender labels after Doug approves exact wording; cousins are not live-present.',
  };
}

// Signed cousin bundles: HMAC-SHA256 with a Doug-held key supplied by the
// operator (env or direct call). No default key exists; unsigned = refused.
function signBundle(payload, key) {
  if (!key || String(key).length < 16) throw new Error('bundle key must be at least 16 characters (Doug-held)');
  const body = JSON.stringify(payload);
  const scan = scanSecrets(body);
  if (!scan.ok) throw new Error(scan.reason);
  const signature = crypto.createHmac('sha256', String(key)).update(body).digest('hex');
  return { version: 'genesis-bundle-1', payload, signature, gates: GATES, status: STATUS };
}
function verifyBundle(bundle, key) {
  if (!bundle || bundle.version !== 'genesis-bundle-1' || !key) return { ok: false, reason: 'unsupported bundle or missing key' };
  const expected = crypto.createHmac('sha256', String(key)).update(JSON.stringify(bundle.payload)).digest('hex');
  const a = Buffer.from(expected); const b = Buffer.from(String(bundle.signature || ''));
  return { ok: a.length === b.length && crypto.timingSafeEqual(a, b) };
}

// Checkpoint restore review: diff counts only; restore itself is a separate
// operator-confirmed step in the server.
function restoreReview(current, snapshot) {
  const count = (x) => (Array.isArray(x) ? x.length : x?.records?.length ?? 0);
  const fields = ['memory', 'pltms', 'learning', 'approvals'];
  const diff = {};
  for (const f of fields) diff[f] = { current: count(current[f]), checkpoint: count(snapshot[f]), delta: count(snapshot[f]) - count(current[f]) };
  return { diff, requires_operator_review: true, restored: false, status: STATUS };
}

// Held-out learning evaluation vs the strongest simple baseline (train mean).
// Predictor: exponentially weighted recent scores. Losses reported plainly.
function heldOutEvaluate(records, holdoutFraction = 0.25) {
  const scores = (records || []).map((r) => Number(r.score)).filter((s) => s >= 1 && s <= 5);
  if (scores.length < 8) return { ok: false, reason: 'need at least 8 scored records', n: scores.length };
  const cut = Math.max(4, Math.floor(scores.length * (1 - holdoutFraction)));
  const train = scores.slice(0, cut); const test = scores.slice(cut);
  const mean = train.reduce((a, b) => a + b, 0) / train.length;
  let ewma = train[0]; for (const s of train.slice(1)) ewma = 0.4 * s + 0.6 * ewma;
  const mae = (pred) => test.reduce((a, s) => a + Math.abs(s - pred), 0) / test.length;
  const baselineMae = mae(mean); const modelMae = mae(ewma);
  return {
    ok: true, n: scores.length, train_n: train.length, holdout_n: test.length,
    baseline: 'train-mean', baseline_mae: +baselineMae.toFixed(4),
    model: 'ewma(alpha=0.4)', model_mae: +modelMae.toFixed(4),
    delta_mae: +(modelMae - baselineMae).toFixed(4),
    verdict: modelMae < baselineMae ? 'model beats baseline on this holdout'
      : modelMae > baselineMae ? 'LOSS: model worse than baseline on this holdout' : 'tie with baseline',
  };
}

module.exports = { GATES, STATUS, PRINCIPLES, scanSecrets, gradeClaim, familyDraft, signBundle, verifyBundle, restoreReview, heldOutEvaluate };
