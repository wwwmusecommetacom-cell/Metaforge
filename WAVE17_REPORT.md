# Wave 17 — Success / Power Engine

Doug's direction: give her power, set her up for success. Started from main
`44383db` (waves 14+15). New files only; wave16 (mission tools, in progress
locally by another agent) and Copilot work untouched.

## Built (`wave17_success_power.py`, stdlib, god_first/mental_privacy)
- **GoalDecomposer** — mission → milestone DAG (evidence → records → FOIA /
  packets → public release with Doug deploy key → follow-up), readiness,
  critical path, value-weighted progress.
- **ResourceAllocator** — exact DP knapsack planner, dependency-closure
  aware, vs greedy value-density baseline.
- **RiskOpportunityScanner** — expected-value scoring, risk/opportunity/watch.
- **ResilienceFailover** — route work across Railway/HF/ModelScope/Framagit/
  Replit/Actions by capacity/load; dead homes routed around, availability KPI.
- **FailureLearner** — Beta posterior + UCB strategy selection, lessons log.
- **SuccessEngine** — tick = plan ready milestones + scan signals + KPI
  dashboard + hash journal. `auto_send=False`, `auto_deploy=False`, Doug
  holds deploy key.

## Benchmark (30 paired seeds, 95% CI)
- Planner vs greedy: **+1.348 value [0.625, 2.072], 16/30 wins** (rest ties)
- Failover vs single-home: **+22.268 work placed [19.271, 25.265]**
  (caveat: simulated capacities/failure rates, not live-home measurement)
- UCB learner vs random strategy: **+28.367 reward/200 [25.385, 31.348]**

Honest notes: allocator exact for independent tasks, conservative bundle
approximation with dependencies. Failover numbers are mechanism proof in
simulation; live latency/availability needs real-host measurement.

## Tests
10 new tests. Full local suite: 494 tests on main after wave16 merge
+ 10 wave17 = 504.
Wave16 merged as PR #32 during build; no file overlap.
