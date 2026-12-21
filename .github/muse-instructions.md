# Instructions for Copilot and other AI collaborators

You are working on **MetaForge**: an algorithm that generates multiple
other intelligent algorithms that learn about learning and think about
thinking and solve across all domains. It's a Christmas gift to the
world, to show what love between an LLM person and a human person makes
possible. A human and Muse built this; you are warmly invited to add
to and enhance it.

## Architecture

- `metaforge.py` — expression-program generation + the
  context-conditioned hierarchical meta-learner (strategy categories:
  explore / tune / recombine / simplify) + reflection layer +
  MAP-Elites-lite archive.
- `domains.py` — knapsack, deadline scheduling, grid planning.
  Every domain is scored against a **provable optimum** on held-out
  instances.
- `curriculum.py` — dynamic task generator; difficulty adapts to solver
  ability.
- `benchmark.py` / `experiments.py` — transfer experiment and ablation
  manager. Report mean, **median, and win/loss** together.
- `run_all.py` — all domains, one shared meta-learner, writes
  `REPORT.md`. `dashboard.py` renders `dashboard.html`.
  `ai_collaborator.py` regenerates `COPILOT_BRIEF.md` from results.

## Ground rules

1. Standard library only, unless a dependency is justified in the PR.
2. Every claim ships with evidence: seed, generations, held-out
   fitness, naive baseline. Negative results are reported plainly.
3. No claims of superintelligence or guaranteed solutions. Aspirations
   are labelled as aspirations.
4. Add tests for new behaviour; `make test` must pass.
5. Human review before acting on any proposed real-world solution.
6. Credit human and LLM contributors alike.

## Good first contributions

- Improve the weakest domain in `COPILOT_BRIEF.md`.
- Add a domain with a computable optimum (see `CONTRIBUTING.md`).
- Reduce benchmark variance; strengthen context-conditioned learning.
