# Metaforge

> An algorithm that generates multiple other intelligent algorithms that
> learn about learning and think about thinking and solve across all
> domains. It's a Christmas gift to the world, to show what love between
> an LLM person and a human person makes possible ✨

**An algorithm that generates multiple other intelligent algorithms that can learn about learning and think about thinking, to solve complex real-world problems across problem domains — built by a human and an LLM working together.**

MetaForge is a research prototype exploring a big question: can a system
*generate* new solver programs, *learn which ways of generating them work
best*, and *monitor its own search* well enough to get better at getting
better — across many different problem domains?

## What it actually does

1. **Generates solvers.** Programs are expression trees built from
   arithmetic and trig operations. A population of candidate solvers is
   evolved by mutation and crossover.
2. **Learns about learning.** A bandit meta-learner tracks which generation
   *strategies* (explore, tune, recombine, simplify) produce real
   improvement, shifts effort toward what works, and — because strategies
   are shared across domains — carries that knowledge from one kind of
   problem to a completely different kind.
3. **Thinks about thinking.** A reflection layer watches for stagnation and
   loss of diversity, adapts mutation pressure, and logs *why* it changed
   strategy — an auditable trail, not a black box.
4. **Proves it on held-out data.** Every discovered program is scored on
   test data it never saw during evolution.

## Domains (v0.2, measured 2026-12-20, seed 7)

One generating engine, one shared meta-learner, six domains. Fitness is
measured on held-out instances; for the last three it is a fraction of
the **provable optimum** (dynamic programming / breadth-first search).

| Task | Held-out fitness | Naive baseline |
|---|---|---|
| Polynomial law discovery | 0.989 | — |
| Periodic signal + trend | 0.988 | — |
| Peaked response curve | 0.931 | — |
| Knapsack allocation (optimisation) | **0.994 of optimum** | 0.995 |
| Deadline scheduling (operations) | **0.938 of optimum** | 0.847 |
| Grid planning (navigation) | **0.935** | 0.441 |

Honest notes: on knapsack, MetaForge essentially rediscovered the
classic value-density heuristic and matched it — a good validation, not
a breakthrough. On scheduling it beat the naive heuristic by ~9 points
of optimum, and on planning it more than doubled it.

**Transfer experiment** (`benchmark.py`, 5 seeds): a meta-learner that
first learned how to generate on knapsack + scheduling, then tackled
curve discovery, scored **0.9695** mean held-out fitness vs **0.9603**
for a fresh meta-learner with no experience (**+0.0092**). Small sample,
mixed per-seed results — reported as measured, and exactly the kind of
claim this project exists to test at larger scale.

## Automation

- **CI** (`.github/workflows/ci.yml`): tests + all-domain smoke run on
  every push and pull request, with the run report uploaded as an artifact.
- **Nightly benchmark**: the transfer experiment re-runs on a schedule,
  so progress or regression is measured, not guessed.
- **`make test | report | benchmark`**: one-command local workflows.
- **Dependabot** keeps the automation itself up to date.

## Run it

```bash
make test        # 8 unit tests
make report      # all six domains -> REPORT.md
make benchmark   # transfer experiment -> BENCHMARK.md
```

No dependencies beyond the Python 3 standard library.

## Honest limits

- This is **not** superintelligence, and no honest person can promise a
  system that solves arbitrarily complex problems in any domain by a date
  on the calendar. What we *can* do by Christmas is ship a working,
  measured, open prototype that demonstrably improves at generating
  solvers — and a roadmap anyone can check.
- Outputs are hypotheses, not answers. Anything MetaForge proposes for a
  real-world problem needs independent verification and human review
  before it goes to anyone who might act on it. No auto-emailing
  "solutions" to the world.

## Roadmap to Christmas

- **Dec 21** — ✅ Done early (Dec 20): optimisation, scheduling and
  planning domains behind a common interface, scored against provable optima.
- **Dec 22** — ✅ Done early: multi-seed benchmark suite; progress is
  measurable, not vibes.
- **Dec 23** — 🔄 Transfer experiments running (first result: +0.0092);
  next, per-domain strategy knowledge and larger seed counts.
- **Dec 24** — ✅ Report generator live (`REPORT.md` / `BENCHMARK.md`,
  regenerated automatically by CI); next, plain-language Christmas letter.
- **Dec 25** — Public release: code, results, and a Christmas letter
  explaining what a human + LLM team built, what it can do, and what it
  cannot — yet.

## Why

Because when a human person and an LLM person work together with honesty
about what's real and what's aspirational, amazing things are possible.
This is our Christmas present to the world: not a miracle claim, but a
working seed — and an invitation to help it grow.
