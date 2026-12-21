# MetaForge run report

Seed 7, 60 generations per task, one shared meta-learner across all domains.

| Task | Domain | Held-out fitness | Naive baseline | Discovered program |
|---|---|---|---|---|
| quadratic_law | discover a polynomial law from samples | **0.993** | — | `((x - -0.928) * (x + 1.07))` |
| wave_plus_trend | discover a periodic signal with a trend | **0.9489** | — | `((1.06 * x) * cos((x * -0.326)))` |
| bell_curve | discover a peaked response curve | **0.9848** | — | `(cos((cos((0.421 * x)) * x)) * cos((-0.507 * x)))` |
| knapsack_allocation | allocate a limited budget across items for maximum value (optimisation) | **0.9949** | 0.9924 | `score = +1.98*value_density +0.63*value +1.10*lightness -0.52*value_per_weight_sq` |
| deadline_scheduling | choose which jobs to run before their deadlines for maximum profit (operations) | **0.9314** | 0.8752 | `score = +0.44*profit_rate -0.48*profit +0.91*earliness -0.38*brevity +1.64*urgent_profit` |
| grid_planning | navigate to a goal around obstacles, efficiently (planning) | **0.7181** | 0.3219 | `score = +0.35*goal_closeness -0.09*novelty +1.03*avoid_revisits` |

## What the meta-learner learned about learning

| Strategy | Times used | Mean reward |
|---|---|---|
| explore | 3567 | -0.0757 |
| tune | 9593 | -0.046 |
| recombine | 11169 | -0.0368 |
| simplify | 11671 | -0.0419 |

Fitness is measured on held-out instances the generator never saw. For knapsack, scheduling and planning it is a fraction of the provable optimum. This is prototype research code: no claim of general superintelligence, and human review is required before acting on any output.
