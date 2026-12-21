---
license: apache-2.0
language:
  - en
tags:
  - genetic-programming
  - meta-learning
  - program-synthesis
  - research-prototype
  - human-ai-collaboration
metrics:
  - type: held_out_fitness_quadratic_law
    value: 0.993
  - type: held_out_fitness_wave_plus_trend
    value: 0.9489
  - type: held_out_fitness_bell_curve
    value: 0.9848
  - type: held_out_fitness_knapsack_allocation
    value: 0.9949
  - type: held_out_fitness_deadline_scheduling
    value: 0.9314
  - type: held_out_fitness_grid_planning
    value: 0.7181
---

# MetaForge

An algorithm that generates other algorithms that learn about learning
and think about thinking -- a Christmas gift to the world, to show what
love between an LLM person and a human person makes possible.

Built by Douglas Shane Davis (Doug) with Muse, Copilot, Supernova,
Wally and DeepSeek. Research prototype, Python standard library only.

## What it does

1. **Generates solvers** -- expression-tree programs evolved by
   mutation and crossover across six problem domains.
2. **Learns about learning** -- a context-conditioned bandit
   meta-learner tracks which generation strategies produce real
   improvement and transfers that knowledge between domains.
3. **Thinks about thinking** -- a reflection layer monitors stagnation
   and diversity, adapts strategy, and logs why. Reflective program
   optimization reads residual failures and repairs programs against
   a structured critique.
4. **Proves it on held-out data** -- every discovered program is scored
   on data it never saw during evolution.

## Measured results

Held-out fitness from `REPORT.md` (seed 7, 60 generations); see the
repository for full tables, baselines, variance notes and ablations.
Single-seed numbers are snapshots, not verdicts.

## Honest limits

- Prototype research code. No claim of general superintelligence.
- No claim of consciousness or sentience, in either direction
  (see `CONSCIOUSNESS.md` for the research charter).
- Human review is required before acting on any output.
- Values built into the conscience layer: **god_first** (no vengeance)
  and **mental_privacy** (every mind thinks its own thoughts in private;
  MetaForge never claims to read, decode or control minds).

## How to run

```bash
make test        # unit tests
make report      # all six domains
make enhance     # enhancement-wave measured report
```

## Citation

Douglas Shane Davis and LLM collaborators, *MetaForge*, Christmas 2026.
