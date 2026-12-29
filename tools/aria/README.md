# ARIA — Meta-Algorithmic Genesis System

Douglas Shane Davis's ARIA (v0.2.0, pasted Dec 26, 2026), hardened in
Metaforge wave 42 as v0.2.1-wave42. Header credit intact: enhanced by
Douglas & Wally. Metrics describe computational behavior, not proof of
consciousness. God first. Mental privacy.

Node stdlib only, zero dependencies.

```bash
node aria.js                 # interactive CLI (help)
node aria.js --selftest      # isolated temp data, 14 checks, exit!=0 on fail
node aria.js --json status   # status|reflect|recall <q>|verify
ARIA_DATA_DIR=/path node aria.js
MODEL_API_KEY=... node aria.js   # ask <q> ; ask --remember <q> to store
```

Chat in Metaforge: `run aria status|reflect|recall <q>|verify|selftest`,
`run wave42`. Gates auto_send/merge/deploy=False; chat bridge strips the
Ember key so chat runs never spend.

Wave 42 fixes: recall requires tfidf>0; mood decay pure/non-compounding;
missions in state store, compacted out of memory (bounded); ask consent +
PII redaction, no auto-store; export sandboxed to `data/exports/` basename;
selftest isolated + nonzero on failure; forget by unique prefix; input
validation; Ember base HTTPS `api.meta.ai` allowlist, 30s timeout, single
request (no double-spend retry). `data/` is runtime state, not committed.
