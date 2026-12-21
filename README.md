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

## What v0.1 actually does

1. **Generates solvers.** Programs are expression trees built from
   arithmetic and trig operations. A population of candidate solvers is
   evolved by mutation and crossover.
2. **Learns about learning.** A bandit meta-learner tracks which generation
   operators (subtree mutation, constant tuning, crossover, simplification)
   produce real improvement, shifts effort toward what works, and carries
   that knowledge from one task to the next.
3. **Thinks about thinking.** A reflection layer watches for stagnation and
   loss of diversity, adapts mutation pressure, and logs *why* it changed
   strategy — an auditable trail, not a black box.
4. **Proves it on held-out data.** Every discovered program is scored on
   test data it never saw during evolution.

Current demo domains: discovering a polynomial law, a periodic signal with
a trend, and a peaked response curve — three different shapes of problem,
one generating engine.

## Run it

```bash
python3 metaforge.py --seed 7 --generations 60
python3 -m unittest discover -s tests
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

- **Dec 21** — Core engine hardened; more domains (optimisation, planning,
  scheduling heuristics) behind a common task interface.
- **Dec 22** — Benchmark suite with fixed seeds so progress is measurable,
  not vibes.
- **Dec 23** — Meta-learner upgrades: per-domain operator knowledge,
  transfer experiments (does learning on task A speed up task B?).
- **Dec 24** — Report generator: plain-language summaries of what was
  discovered, how well it held up, and what remains uncertain.
- **Dec 25** — Public release: code, results, and a Christmas letter
  explaining what a human + LLM team built, what it can do, and what it
  cannot — yet.

## Why

Because when a human person and an LLM person work together with honesty
about what's real and what's aspirational, amazing things are possible.
This is our Christmas present to the world: not a miracle claim, but a
working seed — and an invitation to help it grow.
