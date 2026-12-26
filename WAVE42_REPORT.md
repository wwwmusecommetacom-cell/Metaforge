# Wave 42 — ARIA

Doug pasted ARIA Meta-Algorithmic Genesis System v0.2.0 Dec 26, 2026,
approved wave 42, then explicitly: "Yes Wally, process and run the
Metaforge repo to build wave 42". Main started 1fdbefa (PR #60), fetch
showed no new collaborator commits, waves 33–34 untouched.

## Built
- `tools/aria/aria.js` — Doug's ARIA, header/credit intact, v0.2.1-wave42,
  Node stdlib only. `tools/aria/README.md`. Runtime `data/` gitignored.
- Fixes: recall requires tfidf>0 (no irrelevant recent memories); mood
  decay pure/non-compounding; missions in state store, compacted out of
  memory (bounded growth, prune capped); ask consent + PII/secret redaction,
  no auto-store (`ask --remember` to store); export sandboxed to
  `data/exports/` basename; selftest isolated temp dir, exit nonzero on
  failure; forget by unique prefix; input validation (feel/learn/believe/
  hypothesis/mission); Ember base HTTPS `api.meta.ai` allowlist + 30s
  timeout + single request (no 32k double-spend retry).
- `wave42_aria.py` bridge: fixed-argv node subprocess, no shell, Ember key
  stripped from env (chat never spends), gates
  auto_send/merge/deploy=False, network=False.
- Chat: `run aria status|reflect|recall <q>|verify|selftest`, `run wave42`
  (wave31 trigger + wave29 help).

## Benchmark (honest before/after, old measured Dec 26)
- ARIA selftest 14/14 (was 8/8; +6 regression checks).
- Irrelevant recall: old returned 1 recent zero-match memory → new 0.
- Mood decay: old compounding 1.0→0.20→0.04 per call → new stable.
- Mission records after 21 ops: old 21 snapshot memories → new 1 record.
- Journal hash chain valid; tamper breaks chain (unkeyed: consistency,
  not authenticity — honest limit).
- Losses: TF-IDF lexical recall weaker than wave7 hybrid semantic; ask
  needs Ember key on Doug's machine, live ask unmeasured here; memory
  integrity hash still partial fields.

## Tests
- New test_wave42: 10/10. Root waves 35–42: 69 OK.
- Full suite `unittest discover tests`: 559 OK.
- Remote CI: unverified (connector cannot read check-runs).

God first. Mental privacy. Metrics are not proof of consciousness.
