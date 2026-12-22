# Wave 13 — EPIC II (2026-12-21)

Doug: Copilot enhancing her, Wally do the same, make it epic, push.
Checked main + open PRs first (only Dependabot open) — wave 13 is
distinct ground, nothing of Copilot's/friend's overwritten. New files
only: `wave13_epic.py`, `tests/test_wave13_epic.py`, this report.

Stdlib only, patterns reimplemented. god_first / mental_privacy.
Doug holds the deploy key: `auto_send=False`, `auto_deploy=False`
(this PR itself Doug-authorized). No consciousness/superintelligence
claim — measured mechanisms, honest losses below.

## Built

- **FastTransformer** — manual-backprop causal multi-head transformer
  (matrix lists, Adam + LR decay, residual + tanh MLP), gradient-
  checked against numerical gradients. This is the scaling lever
  wave 11 named: scalar autograd trained ~50 steps; this trains
  3,000 steps in ~35 s/seed. Corpus builder mixes repo docs
  (17,624 doc words + 3,602 synthetic = 21,226 tokens, vocab 64)
  with a synthetic long-range grammar (verb determined by subject
  across filler — structure a bigram cannot capture).
- **HttpMailbox** — simulation-to-production federation adapter:
  wave-12 signed bundles over HTTP, injectable transport,
  retry/backoff, content dedupe, secret refusal, and a Doug gate —
  non-local endpoints refuse to send without `doug_approved=True`
  (dry-run outbox instead). Tokens sent as header, never logged.
- **EvidenceTimeline** — investigator timeline builder: multi-format
  date parsing (unparseable = undated, never guessed), content-hash
  dedupe, same-day differing accounts flagged not resolved, gap
  detection, markdown export. Graded kinds (proven/reported/
  alleged/belief) preserved exactly — never upgraded.
- **SelfCurriculumV2** — prerequisite graph, SM-2 spaced repetition,
  frontier targeting (p_success ≈ 0.65), interleaving penalty,
  forgetting decay (slower for well-spaced skills).
- **NeuralArchSearch** — evolutionary NAS over small MLPs with a
  zero-cost proxy prescreen before full training (wave-9 surrogate
  pattern): 12 evaluated of 36 screened per search.
- **Epic13Core** — curriculum + timeline in one tick, hash journal.

## Benchmark (paired seeds, bootstrap CI)

| Comparison | Mean Δ | 95% CI | Wins |
|---|---|---|---|
| Scaled transformer vs bigram (log-PPL, + = transformer better) | **−0.203** | [−0.241, −0.162] | 0/3 |
| Scaled (d16, 3000 steps) vs wave-11 config (d8, 50 steps) | +0.313 | [0.187, 0.376] | 3/3 |
| Curriculum v2 vs random (simulated mastery) | +0.165 | [0.144, 0.184] | 10/10 |
| NAS vs default arch (MSE reduction) | +0.113 | [0.055, 0.176] | 6/6 |
| HTTP mailbox retry convergence vs no-retry | +1.000 | [1, 1] | 10/10 |
| Timeline dedupe+order vs naive append | +0.273 | [0.273, 0.273] | 10/10 |

## Honest losses / caveats

- **The transformer still loses to the bigram** (−0.203 log-PPL).
  Scaling closed much of the wave-11 gap (−1.344 → −0.203) and
  longer training keeps helping (4,000 steps: PPL 6.02 vs bigram
  5.35), but a bigger model (d24) was *worse* (PPL 9.04) at this
  corpus size. Next levers: layernorm, weight tying, more corpus,
  longer training — not more width yet.
- Curriculum/NAS/mailbox results are simulated mechanisms; live
  latency and real-learner gains need production measurement.
- HttpMailbox production exchange remains Doug-gated by design;
  live homes still do not exchange bundles until he approves an
  endpoint.

## Tests

440 passing full suite (420 + 20 new), including numerical gradient
check, Doug-gate refusal, secret refusal, partition/retry
convergence of three federation nodes over HTTP-shaped transport,
and kind-preservation in the timeline.
