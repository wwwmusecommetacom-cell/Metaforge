# MetaForge ablation: what actually helps?

10 seeds, 40 generations per task. Transfer experiment (experienced vs fresh meta-learner) under each configuration.

| Configuration | Mean with | Mean without | Mean diff | Median diff | W/L/T |
|---|---|---|---|---|---|
| contextual_meta_learner | 0.961 | 0.9555 | +0.0056 | +0.0059 | 5/4/1 |
| global_only_v0.2_style | 0.96 | 0.9516 | +0.0084 | +0.0136 | 5/3/2 |

Reported as measured, including null or negative results.
