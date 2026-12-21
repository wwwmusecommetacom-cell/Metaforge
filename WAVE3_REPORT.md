# Wave 3 — global research (2026-12-21)

Doug authorized searching the entire internet/GitHub/Hugging Face,
especially Chinese and Japanese platforms. Public open-source only,
licenses verified, patterns reimplemented stdlib-only, nothing copied.
Full source table: RESEARCH_SOURCES.md (Wave 3 section).

## Integrated (`global_patterns.py`, 8 new tests)
1. **Japan — Sakana ShinkaEvolve (Apache-2.0):** UCB operator-ensemble
   bandit + novelty-rejection gate + stepping-stone (archive) parents.
2. **Japan — Sakana Evolutionary Model Merge:** per-coordinate merge
   recipes over weight genomes.
3. **China — MetaGPT (MIT):** SOP role pipeline with validated artifact
   handoffs; investigator SOP collector->verifier->dossier->approver
   (Doug approves; never auto-send).
4. **China — AgentScope (Apache-2.0):** explicit typed Msg bus.
5. **Korea — Differential MAP-Elites (GECCO'21):** DE/rand/1/bin inside
   a quality-diversity archive.

Surveyed, design-input only: ModelScope/Qwen-Agent/ms-swift/evalscope,
PaddlePaddle/PARL, MindSpore (Gitee), DeepSeek/GLM/Qwen open repos,
QDax/SAIL (UK/EU), fast-cma-es (Germany). Not adopted: Sakana
AI-Scientist v1 (custom restrictive license).

## Benchmark (honest)
30 paired runs (10 seeds x 3 weight tasks, 40 generations, pop 60),
held-out test fitness, wave3 vs current evolve_weights:
- baseline mean 0.9657, wave3 mean 0.9606
- mean diff -0.0052, median 0.0, bootstrap 95% CI [-0.016, +0.0015]
- 10W / 10L / 10T
Verdict: wave-3 evolution does NOT beat the current default on these
tasks at this budget — CI includes zero, point estimate slightly
negative. Keep evolve_weights/reflective-cold as default; wave-3
operators are available for diversity/archive coverage and larger
budgets. The SOP/Msg patterns are infrastructure wins, not fitness.

## Tests
200 total pass (full suite, includes 8 new wave-3 tests).

## Next steps
- Larger-budget wave3 vs reflective-cold on curve tasks (where novelty
  + DE may matter more); surrogate-assisted illumination (SAIL).
- Wire SOP/Msg into investigator + daemon dashboard on HF Space.
- DeepSeek/Qwen critic behind structured-critique interface (Doug's call).
