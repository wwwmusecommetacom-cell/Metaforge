# Wave 9 — Neural-Live: wave-8 neural nets in live evolution/autonomy

Doug authorized: continue, push boundaries, merge. Built on wave-8 head
`c291b94` (354 tests); latest main rechecked before push, other contributors'
work untouched. Stdlib only, god_first/mental_privacy, external actions
Doug-gated (`auto_send=False`, `auto_merge=False`), no consciousness or
superintelligence claims.

## Built (`wave9_neural_live.py`)
- **NeuralSurrogate** — RegularizedKAN (wave-8 KAN, ridge=1.0; measured:
  unregularised spline edges overfit at ~60 labels, MSE 2.9 → 0.81) +
  4 bagged KANs + TinyMoE on mean-feature projection (down-weighted 0.25,
  measured). Uncertainty = ensemble disagreement + novelty distance.
  `prescreen()` selects an evaluation budget by UCB acquisition
  (β=0.2, swept: β=1.0 over-explores) plus random explore slots — never
  fully trust the surrogate.
- **ActiveLearner** — uncertainty sampling loop against a caller oracle,
  counts every label spent.
- **ReservoirWorldModel** — echo-state reservoir over fitness history,
  imagination rollouts / trend before spending evaluations.
- **SpikingCuriosity** — LIF spike-rate intrinsic bonus, familiarity
  discount, reward-modulated STDP from wave 8.
- **SocietyDebateBrain** — society debate over mock brain providers
  (gemini/openrouter/qwen-local/KAN/MoE stand-ins, injectable transport,
  no live calls), Beta track-record weighting, abstention band,
  guardrail veto.
- **SelfModProposals** — measured benchmark gaps → SelfModSandbox
  proposals, all awaiting Doug, nothing auto-applied/merged.
- **NeuralLiveCore.tick** — one autonomy tick integrating all of the
  above: prescreen pool, curiosity per candidate, reservoir trend,
  plan debate, gap proposals, approval queue.

## Benchmark (30 paired seeds, bootstrap-style 95% CI, `wave9_report.json`)
Synthetic fitness with interactions + label noise (σ=0.15), pool 400,
history 60 labels, prescreen budget 25:

| Metric | Mean | 95% CI | Wins |
|---|---|---|---|
| Surrogate best − random best (same eval budget) | **+0.458** | [+0.277, +0.639] | 24/30 |
| Regret vs evaluate-all (400 evals) | 0.076 | [−0.003, +0.155] | — |
| Evaluations saved vs evaluate-all | **315 / 400 (78.8%)** | — | — |

Honest read: prescreening spends 85 evaluations instead of 400 and lands
within ~0.08 fitness of the pool best, beating random selection at the
same budget by +0.46 with CI clearing zero. Caveats: synthetic fitness,
KAN-friendly additive structure; live-domain (real solver candidates)
re-measure needed before trusting the savings ratio. Earlier harder
config (history 40, budget 15, β=1.0) was materially worse — reported in
development, β and ridge were swept, not assumed.

## Tests
16 new tests (`tests/test_wave9_neural_live.py`); full suite count in
merge commit message.
