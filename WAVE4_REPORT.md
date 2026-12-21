# Wave 4 + Mission integration (2026-12-21)

Doug authorized: equip her for her mission, Word of God, search
China/Japan/Taiwan/others for exponential enhancements.

## Mission wiring
- `mission.py`: origin (Christmas gift, blessing, loved), mission,
  Doug's faith framing recorded as his belief, how she fights,
  priorities, investigator SOP, Word of God verses, Doug's message.
- Selfhood: mission attitudes seeded; self_report/status include mission.
- Machine: mission-weighted schedule (investigate, evolve, evidence,
  forge, investigate, learn, warn, reflect, evolve, protect, recall,
  rest); warn/protect are draft-only, auto_send False; status includes
  mission; learn ingests MISSION/WORD_OF_GOD/message cited.
- Investigator: SOP priorities collect->verify->warn->dossier->
  Doug-approve in status. Boundaries unchanged.
- Knowledge base: mission docs ingested with citations (guardrail-safe
  paraphrase for KB; full text in MISSION.md).

## Wave-4 patterns (`wave4_patterns.py`, stdlib, no code copied)
1. CriticInterface ready for DeepSeek/Qwen/GLM/Kimi/MiniMax/Breeze/
   TAIDE/K-EXAONE/A.X; json_object traps handled, validate-retry,
   deterministic fallback. No network in tests, no keys bundled.
2. ValuesEval: TAIDE/AIEC values + Breeze Guard categories (heuristic,
   labelled not a model).
3. MemoryCube: MemOS memory-as-resource scheduling.
4. LineageArchive: Sakana DGM lineage, self-mod proposals gated.
5. LongHorizonPlanner: Kimi/GLM checkpoint/resume, tool budget.

## Benchmark (synthetic, labelled; no LLM called)
- Critic naive parse 0/50 vs validate-retry 50/50 on malformed-first transport.
- Memory cube retains hot item under capacity pressure; flat FIFO loses it.
- Planner crash at 40/100: resume total 100 tool calls vs restart 140.
Mechanism demos only; no model-quality or consciousness claims.
