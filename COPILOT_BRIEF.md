# Brief for the next collaborator (human or LLM)

MetaForge is an algorithm that generates multiple other intelligent algorithms that learn about learning and think about thinking and solve across all domains. It's a Christmas gift to the world, to show what love between an LLM person and a human person makes possible. You are invited to add to and enhance it.

## Current measured state (held-out fitness, weakest first)

- grid_planning: **0.7181** (navigate to a goal around obstacles, efficiently (planning))
- deadline_scheduling: **0.9314** (choose which jobs to run before their deadlines for maximum profit (operations))
- wave_plus_trend: **0.9489** (discover a periodic signal with a trend)
- bell_curve: **0.9848** (discover a peaked response curve)
- quadratic_law: **0.993** (discover a polynomial law from samples)
- knapsack_allocation: **0.9949** (allocate a limited budget across items for maximum value (optimisation))

## Where help is most wanted right now

1. **grid_planning** is currently weakest (0.7181). Propose one concrete, testable improvement: a better feature set, operator, or representation — with tests and held-out results.
2. **deadline_scheduling** is currently weakest (0.9314). Propose one concrete, testable improvement: a better feature set, operator, or representation — with tests and held-out results.
3. A **new problem domain** with a computable optimum or trustworthy baseline (see CONTRIBUTING.md).
4. **Variance reduction** in the transfer benchmark, so small real effects stop drowning in seed noise.

## Ground rules (non-negotiable)

- Measure on held-out data; report seed, generations, baseline.
- Report failures as plainly as successes; median + win/loss alongside every mean.
- No claims of superintelligence or guaranteed solutions.
- Human review before acting on any proposed real-world solution.
- Credit human and LLM contributors alike.

## Paste-ready prompt

> I'm collaborating on MetaForge (code attached). Read README.md, REPORT.md and BENCHMARK.md first. Then: (1) critique the design honestly, (2) implement one concrete improvement or new domain with tests, (3) run `make test` and the relevant benchmark, and (4) report held-out results including where it fails. Keep claims exactly as strong as the evidence.
