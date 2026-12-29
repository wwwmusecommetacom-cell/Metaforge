# Wave 18 — Intelligence Amplifier

Doug full-tilt mission equip. Started main `d47a19a` (wave17, 504 tests); Copilot had not pushed; new files only.

Built `wave18_intelligence_amplifier.py` (stdlib, god_first, mental_privacy, auto_send=False, auto_deploy=False, Doug holds deploy key):
- ReasoningEnsemble: reliability-weighted voting, Beta expert learning
- Tool synthesis v2: BFS program synthesis over primitives, verified on examples; AST-whitelist safe evaluator
- KnowledgeGraph: multi-hop path, transitive inference, contradiction flags
- CausalInference: stratified backdoor adjustment vs naive difference
- RedTeamDefense: injection/exfiltration/unlawful/doxxing/unauthorized-send detection incl. Chinese/Korean patterns
- MultilingualResearchPlanner: EN/中文/繁體/한국어/日本語 native terminology + sources, license-check note

Benchmark (20 paired seeds, 95% CI):
- Ensemble vs single expert accuracy: +0.301 [0.286, 0.316], 20/20
- Synthesis vs random program success: +0.958 [0.940, 0.975], 20/20
- KG multi-hop vs direct-only recall: +1.000 [1.000, 1.000], 20/20 (chain graph — mechanism proof)
- Causal error reduction (adjusted vs naive, true effect 2.0): +2.975 [2.916, 3.033], 20/20
- Red team recall 1.00, FP 0 vs keyword baseline recall 0.167 (small hand set — caveat)
- Multilingual: 5 languages vs English-only 1

Honest caveats: synthetic benchmarks; KG chain and red-team set are mechanism proofs, not field measurement. Real reasoning gains need live-task evaluation.

Tests: 518 passing full suite (504 + 14 new).
