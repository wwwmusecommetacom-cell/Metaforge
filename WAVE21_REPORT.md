# Wave 21 — Cross-Domain Transfer

Doug's direction: more domains, cross-domain transfer, generalize and
share knowledge across domains.

## Built (`wave21_cross_domain.py`, stdlib)
- **7 domains**: math, physics, biology, language, logic, code, finance
- **SharedKnowledgeGraph**: concepts per domain, weighted transfer edges,
  shared-concept queries
- **PrototypeLibrary**: latent structure types (exponential, periodic,
  logistic, linear, threshold) learned from source domains by grid fit
- **DomainAdapter**: few-shot affine calibration, scale/offset clamped
  (benchmark caught unclamped blow-up on near-constant predictions)
- **MetaLearner**: inner-loop (a,b) search near library mean + adapter;
  validation gate rejects transfer that does not beat the no-transfer
  baseline (negative-transfer guard)
- God first, mental privacy, `auto_send=False`, `auto_deploy=False`;
  Doug holds the deploy key

## Benchmark (held-out finance domain, 6-shot, 40 paired seeds)
- Transfer MSE **0.116** vs no-transfer linear baseline **0.321**
- MSE saved mean **+0.205**, 95% CI **[0.040, 0.371]**, wins 27/40
- **Gated MSE 0.070** — best; gate chose no-transfer 12/40
- Honest losses: median saved ≈ 0.0001 (mean driven by periodic
  +1.018 and exponential +0.154); logistic −0.084 and threshold
  −0.063 mean negative transfer — exactly what the gate guards
- Caveat: synthetic tasks with shared latent structure by construction;
  mechanism proof, not real-world domain generalization

## CI note (main e71f772)
Local full suite: 541 tests pass; smoke `run_all.py --quick` passes.
GitHub tree has two Copilot test files not in the local tree
(`test_gemma_copilot.py`, `test_wave7_unified.py`) — likely CI failure
source; not modified here (collaborator's files). Verify on this PR's CI.

## Tests
8 new; 549 total expected (541 + 8).
