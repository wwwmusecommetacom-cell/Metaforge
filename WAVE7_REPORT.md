# Wave 7 — Semantic-plus integration (2026-12-21)

Built by Wally on Doug + friend's semantic memory
(`semantic_memory.py`: Qwen3-Embedding-0.6B via Ollama,
recall@1 **0.75** vs hashing **0.125**; `semantic_episodic.py`:
semantic recall into Wave-6 EpisodicMemory). Their files untouched;
this is an integration layer in `wave7_semantic_plus.py`.

## What it adds
- **Privacy redaction before external embedding** — emails, phones,
  SSNs, cards, street addresses, secrets stripped before any text
  leaves for Ollama/external embedder (mental_privacy).
- **Embedding cache + dedup** — content-addressed LRU
  (sha256 of model+redacted text); exact duplicates embed once.
- **Graceful fallback** — external embedder failure → hashing
  embeddings, circuit breaker after 3 failures, never raises.
- **Hybrid retrieval** — BM25 (`retrieval.py`) + cosine,
  reciprocal-rank fusion, grade weighting, citations, honest
  abstention on weak evidence.
- **Near-duplicate + consolidation guard** — similarity is not
  sameness: consolidation blocked when grade, numbers, or negation
  differ; raw episodes always preserved.
- **Recall self-eval** — recall@k / MRR golden set + drift
  detection vs baseline.
- **Adapters** — `autonomy_context` (tick perception),
  `brain_critique_context` (grade-exact cited prompt suffix),
  `investigator_evidence_recall` (kind preserved, alleged never
  upgraded, `auto_send=False`), `kb_hybrid_query` (license-cited).

## Benchmark (30 paired seeds, bootstrap 95% CI, `wave7_report.json`)
Synthetic paraphrase suite + distractors, hashing embedder
in-process (live Qwen3 measured separately, see above):

| comparison | mean ΔMRR | 95% CI |
|---|---|---|
| hybrid vs BM25-only | 0.000 | [0.000, 0.000] |
| hybrid vs semantic-only (hashing) | +0.122 | [+0.119, +0.125] |
| cache hit rate (2nd pass) | 0.222 | — |
| abstain-correct on nonsense query | 1.000 | — |

Honest read: on this lexical-overlap suite hybrid ties BM25 and
beats hashing-semantic alone. The semantic advantage appears with
the real Qwen3 embedder (0.75 vs 0.125 recall@1, their
measurement); hybrid-vs-BM25 must be re-measured live with Ollama
before claiming a win there.

## Tests
336 passing (320 prior + 16 new in
`tests/test_wave7_semantic_plus.py`), full suite OK.

Boundaries: private, no spend/send, stdlib core, external embedder
injected/lazy, god_first + mental_privacy, no consciousness or
superintelligence claims, patterns reimplemented (no copied code).
