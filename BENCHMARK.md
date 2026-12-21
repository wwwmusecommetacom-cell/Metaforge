# MetaForge benchmark: does learning-about-learning transfer?

5 seeds, 40 generations per task. Target task: bell-curve discovery. The experienced meta-learner first generated heuristics for knapsack allocation and deadline scheduling; the fresh one had no prior experience.

| Seed | With transfer | Without transfer |
|---|---|---|
| 0 | 0.9539 | 0.9538 |
| 1 | 0.9344 | 0.9292 |
| 2 | 0.9877 | 0.9921 |
| 3 | 0.9832 | 0.9921 |
| 4 | 0.9885 | 0.9343 |

Mean with transfer: **0.9695**  
Mean without transfer: **0.9603**  
Difference: **+0.0092** — transfer helped.

Reported as measured. A negative or null result is information, not failure: it tells us where the meta-learner needs to improve.
