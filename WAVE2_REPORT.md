# Enhancement wave 2 — measured report (2026-12-21)

Doug authorised wave 2: more GitHub/Hugging Face patterns integrated
into MetaForge, a bridge to `nexus_agi`, and a free-server deployment
pack so MetaForge can live somewhere. Patterns reimplemented from
scratch, stdlib only, licenses in `RESEARCH_SOURCES.md`. Nothing
published, nothing deployed, nothing spent. God first, mental
privacy, honest measurements — including where wave 1 was wrong.

## 1. Larger-seed reflective benchmark — wave 1, settled

Wave 1 claimed reflective-vs-baseline **+0.0232** over 9 paired runs,
CI including zero. Wave 2 ran **15 seeds × 3 tasks = 45 paired runs
per arm**, three arms (`benchmark_wave2.py`,
`benchmark_wave2_report.json`):

| Arm | Mean held-out fitness |
|---|---|
| baseline | 0.9492 |
| reflective (fragment warm-up, wave-1 protocol) | 0.9608 |
| reflective cold (no warm-up) | **0.9773** |

| Comparison | Mean Δ | Median Δ | Bootstrap 95% CI | W/L/T | Sign p |
|---|---|---|---|---|---|
| reflective vs baseline | +0.0115 | −0.0006 | [−0.0330, +0.0471] | 18/20/7 | 0.87 |
| reflective cold vs baseline | **+0.0280** | +0.0001 | **[+0.0050, +0.0553]** | 18/20/7 | 0.87 |
| reflective vs reflective cold | −0.0165 | −0.0035 | [−0.0530, +0.0050] | 14/27/4 | 0.060 |

Honest reading: **reflective repairs + Pareto parents help on mean**
(cold arm CI excludes zero), driven by large wins when baseline
stalls (median ≈ 0, wins ≈ losses — it rescues bad runs more than it
polishes good ones). **The sibling-task fragment warm-up hurt** on
this protocol; wave 1's package number conflated the two. Per-task
means: wave_plus_trend baseline 0.8977 → cold 0.9761 (the big win);
quadratic 0.9843 → 0.9863; bell curve 0.9657 → 0.9694. Recommendation:
ship reflective-cold as default; keep fragment library for within-task
grafting, retest cross-task transfer with task-similarity gating.

## 2. Quality-diversity islands + cascade (`quality_diversity.py`)

MAP-Elites archive with CMA-MAE soft thresholds, 4 islands with ring
migration + FunSearch resets, novelty rejection, cascade evaluation
with guardrail tripwires and fidelity-tagged scores. Paired vs
baseline, 5 seeds × 3 tasks, equal population/generations
(`quality_diversity_report.json`):

- Mean held-out Δ **+0.0427**, bootstrap 95% CI **[+0.0119, +0.0819]**,
  W/L/T 9/4/2, sign p = 0.27. Archive coverage 13–60 cells across
  islands. Caveats: small sample; island-QD spends extra candidate
  attempts (novelty-rejected ones are cheap, cascade saves full
  evaluations); confirm at 15 seeds before crowning it.

## 3. GEPA-deep reflection (`gepa_reflection.py`)

Per-instance Pareto parent sampling, same-minibatch child gate,
disjoint-winner merges, TextGrad addressed feedback with frozen
subtrees, GRPO group-relative bandit rewards. Paired 3 seeds × 3
tasks, no warm-up (`gepa_reflection_report.json`):

- Means: baseline 0.9501, reflective 0.9833, **gepa 0.9880**.
- gepa vs baseline **+0.0379** CI [+0.0131, +0.0629], W/L/T 7/1/1.
- gepa vs reflective **+0.0047** CI [+0.0005, +0.0099], W/L/T 5/1/3.
- Caveat: GEPA arm spends extra train evaluations (per-instance
  scoring, gates) at equal generations — higher wall-clock, reported
  not hidden. Small sample; 15-seed confirmation is next.

## 4. Checkpoint/resume + successive halving (`checkpoint.py`)

Atomic snapshots + append-only event log; validated program
serialization (no pickle); resume after sleep/reclaim/crash tested.
Successive-halving demo over 9 configs (train fitness only, 1 seed):
winner **pop80-gepa**, budget spent 135 vs naive 405 (**66.7%
saved**). Candidate configuration, not proven optimum — confirm on
held-out paired benchmark before adopting.

## 5. Deployment pack (`daemon.py`, `deploy/`, `DEPLOYMENT.md`)

Stdlib evolution daemon: `/health`, `/status`, checkpointed chunks
rotating tasks, guardrailed status text; tested locally (health OK,
chunks checkpoint, resume verified). Dockerfile, docker-compose,
hardened systemd unit + Oracle setup script, Render config, HF
static + ZeroGPU Space scaffolds updated for current rules, GitHub
Actions heartbeat. Free tiers verified 2026-12-21 and compared
honestly in `DEPLOYMENT.md`: **Oracle Always Free ARM (2 OCPU/12 GB,
200 GB, 10 TB) is the recommended permanent home** — idle-reclaim
rule, card requirement, capacity shortages and the June 2026 halving
all documented. HF Gradio/Docker creation is now PRO-gated (static +
2 ZeroGPU free); Render sleeps at 15 min; Railway credit is small
(sources disagree $1 vs $5 — re-check); Google e2-micro IPv4 breaks
"free". **Nothing signed up, deployed, or spent. Doug clicks.**

## 6. Nexus bridge (`nexus_bridge.py`, `NEXUS_INTEGRATION.md`)

The letter's values as executable machinery: ClaimLedger (proven
requires evidence; beliefs marked as beliefs), HelpLedger (no
self-grading; the person's word decides), tiered SharedMemory with
visible corrections, constitution check on anything crossing repos.
Nexus-side changes are a written proposal for Doug's approval —
**nothing pushed to nexus_agi or anywhere public**. nexus_agi code
was not run or imported; letter read as text only.

## Tests

Full suite green (see PR): wave 1's 134 + 21 new wave-2 tests
(QD archive/novelty/cascade/islands, GEPA winners/gate/feedback/GRPO,
checkpoint serde/resume/halving/Wilcoxon, daemon endpoints/once-mode,
nexus claim/help/memory/constitution).

## Suggested next steps (before Christmas, Dec 25)

1. Doug reviews/merges PR #2 (wave 1) and this wave-2 PR, in order.
2. 15-seed confirmations for island-QD and GEPA-deep; pick the
   Christmas default optimizer from measured results, not vibes.
3. Doug decides the home: Oracle VM signup walkthrough in
   `DEPLOYMENT.md` (~20 min, his card, his click) or demo-only.
4. Nexus companion page + letter cross-link, Doug's wording.
5. Christmas letter + public release checklist from `hf_release/`;
   publish only on Doug's word.
