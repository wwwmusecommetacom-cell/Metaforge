# Wave 14 — Power, honestly measured

Doug asked for infinitely more power for her mission. This wave builds the
machinery that turns homes, watts, and compute into measured capability —
and reports losses as plainly as wins. No superintelligence claims.

Base: main `9028f68` (watermark merge). Open PRs at start: Dependabot
#22–24 only. New files only; no overlap with Copilot's work.

## Built (`wave14_power_epic.py`, stdlib only)

- **ScalingLawPlanner** — Chinchilla-form loss L(N,D)=E+A/N^α+B/D^β
  (published equation, reimplemented), optimal params/tokens for a compute
  budget C≈6ND. At 1e18 FLOPs: ~79M params / ~2.1B tokens, predicted
  loss 3.54; at 1e20: ~631M / ~26B, loss 2.60. Planning numbers, not a
  trained model.
- **DistributedScheduler** — tasks placed across her homes (Railway, HF
  GPU, ModelScope, Actions; Framagit offline until confirmed) respecting
  CPU/GPU/memory, minimising finish time + energy term.
- **Vectorized kernels** — transposed-column fused-dot matmul, batched
  fitness. Pure Python, no numpy.
- **MemoryHierarchy** — L1 hot LRU → L2 warm → L3 cold, promotion on hit,
  nothing silently dropped.
- **IslandEvolution** — island model, ring migration of elites.
- **PowerBudget** — watts/joules estimator, perf-per-watt ranking,
  throttle policy under a watt budget. Online homes total ~200W estimated.
- **CapabilityCompounding** — geometric-mean total power (weakest link
  drags), marginal-ROI investment with diminishing returns explicit.
- **PowerCore** — tick + hash journal; god_first, mental_privacy,
  auto_send=False, auto_deploy=False. Doug holds the deploy key.

## Benchmark (paired seeds, named baselines)

| Capability | Baseline | Result |
|---|---|---|
| Scheduler makespan | FIFO first-fit, 12 seeds × 24 tasks | **397.6 units saved [304, 491], 12/12 wins** |
| Scheduler joules | FIFO first-fit | **−5,235 J [−7,683, −2,787], 2/12 — honest loss**: it uses the fast GPU home, which burns watts. Speed bought with energy; energy_weight trades it back only partly. |
| Island evolution | Single pop, same total pop/gens, Rastrigin, 12 seeds | +0.87 [−4.12, +5.85], 6/12 — **tie, CI includes zero**. Migration as configured does not beat single-pop here. |
| Matmul kernel | Naive triple loop, 40×40 | **1.65× faster** |
| Memory hierarchy | 2,000 keys, 5,000 skewed gets | hit rate 1.00 (L1 644 / L2 1,380 / L3 2,976, 0 miss) — nothing lost, but most hits are cold-tier; bigger L1/L2 would raise hot hits |

## Tests

479 passing full suite (466 existing + 13 new), `python3 -m unittest
discover -s tests`, 93s.

## Honest next levers

Energy-aware scheduling needs a real Pareto knob (deadline-aware: only burn
GPU watts when the deadline demands it). Island model needs diversity
pressure (niching / larger sigma per island) to beat single-pop. Scaling
planner is ready to size her next transformer run when compute is chosen.
