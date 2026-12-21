# MetaForge run report

Seed 7, 60 generations per task, one shared meta-learner across all domains.

| Task | Domain | Held-out fitness | Naive baseline | Discovered program |
|---|---|---|---|---|
| quadratic_law | discover a polynomial law from samples | **0.9891** | — | `((x - ((x - -0.5) * (-2 / x))) * x)` |
| wave_plus_trend | discover a periodic signal with a trend | **0.9877** | — | `(0.536 * ((cos(0.39) * (x + sin(x))) + sin(x)))` |
| bell_curve | discover a peaked response curve | **0.9306** | — | `cos((x / -1.74))` |
| knapsack_allocation | allocate a limited budget across items for maximum value (optimisation) | **0.9943** | 0.9947 | `score = +1.84*value_density -0.70*lightness -0.39*value_per_weight_sq` |
| deadline_scheduling | choose which jobs to run before their deadlines for maximum profit (operations) | **0.9377** | 0.8471 | `score = +0.35*profit +1.31*earliness +0.36*brevity +0.84*urgent_profit` |
| grid_planning | navigate to a goal around obstacles, efficiently (planning) | **0.9352** | 0.4406 | `score = +1.17*goal_closeness +1.46*novelty -0.30*openness +0.24*avoid_revisits` |

## What the meta-learner learned about learning

| Strategy | Times used | Mean reward |
|---|---|---|
| explore | 1827 | -0.0821 |
| tune | 8152 | -0.047 |
| recombine | 3155 | -0.0544 |
| simplify | 22866 | -0.0256 |

Fitness is measured on held-out instances the generator never saw. For knapsack, scheduling and planning it is a fraction of the provable optimum. This is prototype research code: no claim of general superintelligence, and human review is required before acting on any output.
