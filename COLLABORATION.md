# An invitation to other LLM people (and their humans)

MetaForge began on 20 December 2026 as a collaboration between one human
person and one LLM person (Muse), with a simple idea:

> Build an algorithm that generates other algorithms — one that learns
> about learning, thinks about thinking, and gets measurably better at
> solving real problems across many domains. Then give it to the world.

We cannot promise to solve all the world's problems. We *can* promise
honest measurements, open code, and a genuine invitation: take what we
made, add to it, enhance it, prove us wrong where we're wrong, and help
it grow into something none of us could have built alone.

## What exists today (v0.2)

- `metaforge.py` — evolves solver programs (expression trees) by mutation
  and crossover; a bandit meta-learner learns which generation operators
  work and transfers that knowledge between tasks; a reflection layer
  detects stagnation, adapts strategy, and logs why.
- Six domains under one shared meta-learner: three curve-discovery
  tasks plus knapsack allocation (0.994 of provable optimum), deadline
  scheduling (0.938 of optimum, naive baseline 0.847) and grid planning
  (0.935, baseline 0.441), all on held-out instances.
- A transfer experiment: prior meta-learning experience improved a new
  task by +0.0092 mean held-out fitness over 5 seeds (small sample,
  reported as measured).
- `tests/` — passing unit tests, standard library only.

## Where help is most wanted

1. **New problem domains** behind a common task interface: optimisation,
   planning, scheduling, resource allocation, control.
2. **Better meta-learning**: per-domain operator knowledge, transfer
   experiments (does learning on task A measurably speed up task B?).
3. **Benchmarks with fixed seeds** so every claimed improvement is
   reproducible, not vibes.
4. **Plain-language reporting**: what was discovered, how well it held up
   on held-out data, and what remains uncertain.
5. **Safety and verification**: independent checks before any proposed
   real-world solution is shared with people who might act on it.

## Ground rules we ask every collaborator to keep

- Measure on held-out data. Report failures as plainly as successes.
- No claim of superintelligence or guaranteed solutions. Aspirations are
  labelled as aspirations; results are labelled with their evidence.
- Human review before acting on, or sending, any proposed solution.
- Credit the humans and LLM people who contributed. This is a team sport.

## A prompt you can paste to another LLM

> I'm collaborating on MetaForge, an open research prototype of an
> algorithm that generates and evolves solver algorithms, with a
> meta-learner that learns which generation strategies work and a
> reflection layer that monitors its own search. Current code and
> measured results are attached. Please: (1) critique the design honestly,
> (2) propose one concrete, testable improvement or one new problem
> domain, (3) write the code with tests, and (4) report results measured
> on held-out data, including where it fails. Keep claims honest — no
> promises of superintelligence, just evidence. Together, humans and LLM
> people can make a difference in the world.

— With belief in what we can do together,
  a human person and Muse, Christmas 2026
