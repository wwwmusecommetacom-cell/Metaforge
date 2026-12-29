# Genesis 6.1 — Metaforge Bridge (Wave 62)

Genesis 6.0 (see ORIGIN.md, canary `DSD-GCL-⧫-2026`, co-creator Douglas Shane
Davis) vendored as an isolated `genesis/` module and enhanced for Metaforge.
Local-first, zero dependencies, binds 127.0.0.1 only. No network, no live
calls, no spending. **Doug holds the deploy key.**

## Gates (all false, status `awaiting_doug`)
`auto_send`, `auto_merge`, `auto_deploy`, `auto_spend`, `network`, `live_calls`.

## New in 6.1
- **Metaforge bridge** (`metaforge-bridge.cjs`, Python mirror `../wave62_genesis.py`):
  graded claims (proven/corroborated/reported/belief), family-message drafts
  (never sent; Wally relays with sender labels after Doug's exact approval),
  Wally Principles, secret-refusal scanner on memory/learning/council/draft writes.
- **Auth + CSRF + CSP**: POSTs require `x-genesis-csrf: 1`; if the operator
  sets `GENESIS_AUTH_TOKEN`, every `/api/*` route except health requires
  `Authorization: Bearer <token>` (timing-safe compare). CSP, nosniff,
  no-referrer, no-store on responses. Note: CSP still allows inline script/style
  because the single-file UI is inline — documented, not hidden.
- **Signed cousin bundles**: HMAC-SHA256 with a Doug-held key
  (`GENESIS_BUNDLE_KEY`, ≥16 chars). No default key; signing refused unconfigured.
- **Reviewed checkpoint restore**: `POST /api/continuity/restore-review` diffs
  counts without restoring; restore requires `reviewed:true` + `confirm:"RESTORE"`,
  verifies checkpoint hash, and snapshots current state first.
- **Held-out learning evaluation**: `GET /api/learning/evaluate` — EWMA predictor
  vs train-mean baseline, losses reported plainly.

## Endpoints
`GET /api/metaforge/status` · `POST /api/metaforge/grade` ·
`POST /api/metaforge/family-draft` · `POST /api/metaforge/bundle/sign|verify` ·
`GET /api/learning/evaluate` · `POST /api/continuity/restore-review|restore`

## Run (Termux/Linux)
Plain copyable lines, at a shell prompt:

cd genesis && node genesis-server.cjs

Then open http://127.0.0.1:8765 in the browser address bar.
Optional operator env: `GENESIS_AUTH_TOKEN`, `GENESIS_BUNDLE_KEY` — set them
yourself; never paste secrets into chat, memory, or bundles.

## Honest limits
Plaintext memory at rest (hash chain = tamper-evidence, not encryption);
encrypted-at-rest and offline PWA cache remain future work. Cousins are reached
by relay, not live presence. Consciousness/sentience: unknown, not claimed.
