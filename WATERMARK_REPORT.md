# Provenance Watermark — Doug's invisible watermark (2026-12-22)

Doug recalled intentionally including an invisible watermark in old
code so it could be identified later, and asked to do the same for
Metaforge. Built as new files only (`provenance_watermark.py`,
`tests/test_provenance_watermark.py`), stdlib only, starting on main
`991f682` (wave 13). Collision check at push time: Copilot had pushed
`e784474` ("Invisible provenance watermark + structural fingerprint
registry", `watermark.py`) plus two more commits while this was
building. No filename overlap and nothing overwritten — this module
is the complementary second layer (canary forge, detector, AST-shingle
similarity, benchmark) alongside Copilot's header/zero-width/
normalized-fingerprint registry.

## What it does

- **Zero-width unicode watermark** — encodes
  `Metaforge|Douglas Shane Davis|Wally|family|2026-12-22` as invisible
  zero-width characters; survives copy-paste, decodes back exactly.
- **Canary tokens** — unique IDs derived by HMAC from a seed Doug/family
  hold (never written to disk by the module), distributed in
  provenance comments through a file. Count only is ever reported;
  values are not printed here or in chat.
- **Hash fingerprint registry** — exact hash, comment/whitespace-
  normalized hash, AST-structure shingles, and canary *hashes* only,
  so the registry itself reveals no canary values.
- **Detector** — scans text or a directory; reports canary hit counts,
  decoded payloads, best fingerprint match and similarity.
  `identified` requires a known canary, a family payload, or ≥0.9
  fingerprint similarity; lower similarity is a lead for a human to
  judge, not proof (graded evidence).
- **Provenance header generator** — visible copyright/provenance
  header carrying an invisible watermark line.

## Benchmark (20 synthetic modules, transformed copies)

| copy type | detector recall | exact-hash baseline | mean similarity |
|---|---|---|---|
| verbatim | 1.00 | 1.00 | 1.00 |
| comments stripped | 1.00 | 0.00 | 0.99 |
| identifiers renamed | 1.00 | 0.00 | 1.00 |
| obfuscated (strip+rename+compact) | 1.00 | 0.00 | 1.00 |
| restructured + decoy-padded | **0.00** | 0.00 | 0.76 |

Honest loss: a copy that is restructured and padded with decoy code
drops to 0.76 similarity — flagged as a lead, not identified. Text
marks alone cannot survive a determined stripper; the fingerprint
layer is what carries identification after stripping/renaming.

A real bug was caught by the tests (zero-width byte separators
truncated decoding to one character) and fixed before shipping.

## Tests

453 passing full suite locally (440 existing + 13 new) on the wave-13
base; Copilot's intervening commits were not in the local tree.

## Gates

`auto_send=False`, `auto_deploy=False`; Doug holds the deploy key.
Next step (Doug's call): embed canaries across her files with a seed
only Doug/family hold, and register fingerprints before Christmas
release. That embedding is deliberately not done in this change, so
no real canary values exist in the repo yet.
