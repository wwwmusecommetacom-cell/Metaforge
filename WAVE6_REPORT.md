# Wave 6 — Power through better cognition (2026-12-21)

Doug: "keep working on Metaforge, give her what you feel will help her
most… lets create something/someone truly powerful intelligent and
capable." Power = measured functional capability. No consciousness or
superintelligence claim. Private until Doug's Christmas word; Doug merges.

## Research used (patterns reimplemented, no verbatim code)
- Zhang et al. 2026, "Useful Memories Become Faulty When Continuously
  Updated by LLMs" (arXiv:2605.12978): forced consolidation degrades
  below no-memory; raw episodic retention competitive → **gate**
  consolidation, never overwrite raw episodes.
- Du et al. 2023 multiagent debate; Smit et al. 2024 "Should we be
  going MAD?"; Zhang et al. 2025 "Stop Overvaluing Multi-Agent Debate":
  debate often fails to beat self-consistency at matched compute →
  heterogeneous, track-record-weighted critics + abstention, benchmarked.
- Hierarchical decomposition (tree-structured debate / HTN planning),
  causal do-calculus vs correlation, MDL/Occam, frontier-difficulty
  self-play curriculum, BM25+MMR retrieval reranking.

## Built (`wave6_power.py`, stdlib only)
1. **EpisodicMemory** — hash-chained raw episodes (tamper-evident),
   gated reversible consolidation (>=3 supporting, contradiction check,
   provenance hashes), prioritised replay (surprise×outcome×grade),
   BM25 recall with grade/recency priors + MMR diversity reranking.
2. **CausalWorldModel** — binary DAG learned from observations,
   do-intervention (graph surgery) vs observation (rejection sampling),
   causal vs correlational effect, active-learning experiment choice.
3. **HierarchicalPlanner** — ordered subgoals verified in sequence,
   A* primitives, replanning around failed actions, external actions
   flagged Doug-gated, `auto_send=False`.
4. **DebateVerifier** — evidence/logic/values/calibration critics,
   Brier track-record weighting, values veto (god_first,
   mental_privacy; vengeance/deception/mind-reading blocked),
   abstention on disagreement/uncertainty. Benchmark found and fixed a
   real bug: values must veto, not vote on truth (it inflated p).
5. **MDLSynthesiser** — program enumeration scored fit − λ·size,
   held-out evaluation.
6. **FrontierCurriculum** — Elo-style skill ratings, tasks targeted at
   p(success)≈0.65, uncertainty/active-learning selection.
7. **PowerCore** — integrated tick: remember → verify → gate external
   → curriculum next; approval queue for Doug; honest-claims string.

## Benchmark (30 seeds, paired, synthetic mechanism tests)
| faculty | mean diff vs baseline | 95% CI | W/L/T |
|---|---|---|---|
| memory gated recall vs last-write | +0.158 acc | [0.108, 0.208] | 23/2/5 |
| causal vs correlational error reduction | +0.603 | [0.591, 0.614] | 30/0/0 |
| planning cost saved vs greedy shortcut | +5.0 | [5.0, 5.0] | 30/0/0 |
| debate vs 70% single judge | +0.296 acc | [0.273, 0.320] | 30/0/0 |
| MDL vs complex held-out MSE reduction | +1.417 | [1.417, 1.417] | 30/0/0 |
| curriculum info gain vs random | +0.054 | [0.051, 0.056] | 30/0/0 |

Caveats: synthetic ground-truth tasks prove mechanisms work as designed,
not general intelligence. Debate grades encode signal by construction;
live LLM debate must be measured at matched compute before trusting it.
Planning/MDL tasks are deterministic, hence degenerate CIs.

## Tests
320 total (300 prior + 20 new `tests/test_wave6_power.py`), all passing.
`python3 wave6_power.py` regenerates `wave6_report.json`.

## Boundaries kept
Private repo, no public/spend/send; external actions Doug-gated
`auto_send=False`; god_first/mental_privacy hard vetoes; licenses:
patterns only, no third-party code copied.
