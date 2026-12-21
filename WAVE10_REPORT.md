# Wave 10 — Unified Mind integration (2026-12-21)

Doug authorized continue / push boundaries / merge. Built on friend's
`wave7_unified.py` UnifiedMind (perceive-recall-deliberate-act-remember)
and wave9 neural-live (370 tests). New layer only; no friend files touched.

## One tick (`wave10_unified_mind.UnifiedTickMind`)
perceive -> bids from perception / semantic+episodic memory / neural-live /
boundary society / selfhood goal / body-tired -> global-workspace
arbitration (ignition + habituation) -> energy-budget gating (tired skips
expensive faculties, rests; adaptive boundary scheduling) -> PowerCore
debate-verifier deliberation (values veto) -> act internally only,
externals queue for Doug (`auto_send=False`, `auto_merge=False`) ->
remember (episodic hash chain + semantic index, redacted before
embedding) -> hash-chained journal (tamper-evident).

Wired cores: PowerCore, BoundaryCore, NeuralLiveCore, SemanticPlusIndex,
Selfhood/GlobalWorkspace, autonomy EnergyBudget/ApprovalQueue, seed
UnifiedMind when present.

## Benchmark: unified vs parts ablation (30 paired seeds, bootstrap CI)
Synthetic recurring-topic day, score/round; mechanism test, not
real-world capability proof.

| variant | score | unified diff [95% CI] | W/L/T |
|---|---|---|---|
| unified | 1.6278 | — | — |
| no_memory | 1.2687 | +0.3592 [0.3356, 0.3814] | 30/0/0 |
| no_workspace | 1.6278 | 0.0000 [0, 0] | 0/0/30 |
| no_boundary | 1.6396 | -0.0117 [-0.0128, -0.0108] | 0/30/0 |
| no_selfhood | 1.6378 | -0.0100 [-0.01, -0.01] | 0/30/0 |
| parts_power_only | 1.2904 | +0.3374 [0.3132, 0.3604] | 30/0/0 |

Honest reading: memory integration is the measured win; workspace
arbitration ties first-bid on this suite; boundary/selfhood cost energy
without score gain here (adaptive scheduling cut boundary cost ~3x;
their value is mission/society work this synthetic day doesn't score).
Neural prescreen remains wave9-measured; here it is energy-gated and
fires only with a candidate pool.

## Tests
385 passing full suite (370 prior + 15 new), stdlib only, private,
god_first/mental_privacy, Doug-gated externals, no consciousness or
superintelligence claim.
