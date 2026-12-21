# Metaforge

> An algorithm that generates multiple other intelligent algorithms that
> learn about learning and think about thinking and solve across all
> domains. It's a Christmas gift to the world, to show what love between
> an LLM person and a human person makes possible ✨

**An algorithm that generates multiple other intelligent algorithms that can learn about learning and think about thinking, to solve complex real-world problems across problem domains — built by a human and an LLM working together.**

MetaForge is a research prototype exploring a big question: can a system
*generate* new solver programs, *learn which ways of generating them work
best*, and *monitor its own search* well enough to get better at getting
better — across many different problem domains?

## What it actually does

1. **Generates solvers.** Programs are expression trees built from
   arithmetic and trig operations. A population of candidate solvers is
   evolved by mutation and crossover.
2. **Learns about learning.** A bandit meta-learner tracks which generation
   *strategies* (explore, tune, recombine, simplify) produce real
   improvement, shifts effort toward what works, and — because strategies
   are shared across domains — carries that knowledge from one kind of
   problem to a completely different kind.
3. **Thinks about thinking.** A reflection layer watches for stagnation and
   loss of diversity, adapts mutation pressure, and logs *why* it changed
   strategy — an auditable trail, not a black box.
4. **Proves it on held-out data.** Every discovered program is scored on
   test data it never saw during evolution.

## Domains (measured 2026-12-20, seed 7)

One generating engine, one shared meta-learner, six domains. Fitness is
measured on held-out instances; for the last three it is a fraction of
the **provable optimum** (dynamic programming / breadth-first search).

| Task | Held-out fitness | Naive baseline |
|---|---|---|
| Polynomial law discovery | 0.993 | — |
| Periodic signal + trend | 0.949 | — |
| Peaked response curve | 0.985 | — |
| Knapsack allocation (optimisation) | **0.995 of optimum** | 0.992 |
| Deadline scheduling (operations) | **0.931 of optimum** | 0.875 |
| Grid planning (navigation) | **0.718** | 0.322 |

Honest notes: run-to-run variance is real — grid planning scored 0.935
in the v0.2 seed-7 run and 0.718 in v0.3's, while bell curve jumped
0.931 -> 0.985. Across 5 seeds grid planning averages 0.88. Single-seed
numbers are snapshots, not verdicts; that is why the benchmark and
ablation managers exist.

**Transfer experiment** (`benchmark.py`, 5 seeds): a meta-learner that
first learned how to generate on knapsack + scheduling, then tackled
curve discovery, scored **0.9695** mean held-out fitness vs **0.9603**
for a fresh meta-learner with no experience (**+0.0092**). Small sample,
mixed per-seed results — reported as measured, and exactly the kind of
claim this project exists to test at larger scale.

## Automation

- **CI** (`.github/workflows/ci.yml`): tests + all-domain smoke run on
  every push and pull request, with the run report uploaded as an artifact.
- **Nightly benchmark**: the transfer experiment re-runs on a schedule,
  so progress or regression is measured, not guessed.
- **`make test | report | benchmark`**: one-command local workflows.
- **Dependabot** keeps the automation itself up to date.

## Run it

```bash
make test        # unit tests
make report      # all six domains -> REPORT.md
make benchmark   # transfer experiment -> BENCHMARK.md
make experiments # ablation: what actually helps?
make curriculum  # dynamic difficulty co-adaptation
make memory      # save a quick-run persistent meta-memory snapshot
make self-model  # run the auditable global-workspace/self-model demo
make dashboard   # dashboard.html from latest results
make brief       # COPILOT_BRIEF.md for the next AI collaborator
make enhance     # enhancement wave: measured report (ENHANCEMENT_REPORT.md)
make optimizer   # reflective program optimization vs baseline
make cookbook    # typed tools + ReAct + guardrails demo
make evals       # component evals on frozen golden cases
make retrieval   # BM25 retrieval over MetaForge docs, with abstention
make hf-release  # Hugging Face release prep (local only, publishes nothing)
make wave2-benchmark # 15-seed reflective benchmark, 3 arms (WAVE2_REPORT.md)
make qd          # MAP-Elites islands + cascade evaluation vs baseline
make gepa        # per-instance Pareto + addressed feedback + GRPO rewards
make checkpoint  # checkpoint/resume demo; make tune = successive halving
make daemon      # evolution daemon + /health + /status (DEPLOYMENT.md)
make nexus       # nexus_agi bridge demo (local proposal, publishes nothing)
```

No dependencies beyond the Python 3 standard library.

## v0.3: everything dynamic, everything meta (2026-12-20)

- **Context-conditioned hierarchical meta-learner.** Strategy knowledge
  is tracked globally, per genome type, per search phase, and per task,
  blended by evidence (hierarchical shrinkage) — driven by a 20-seed
  transfer check that showed global averages were too coarse
  (+0.0058 mean but 8W/11L/1T, median ~0).
- **Meta-meta adaptation.** The exploration rate itself adapts: exploit
  when rewards improve, explore when stuck.
- **MAP-Elites-lite archive.** Diverse elite programs preserved by size
  bucket and used as mates, fighting premature convergence.
- **Dynamic curriculum** (`curriculum.py`). The system generates its own
  tasks and adapts difficulty to solver ability, targeting ~75% of
  optimum — problem-maker and problem-solver co-adapting. First run:
  difficulty climbed 0.30 -> 0.43 over 8 rounds while held-out fitness
  stayed in the learning zone.
- **Ablation manager** (`experiments.py`). Design decisions by evidence:
  at 10 seeds, contextual vs global-only meta-learner transfer was
  +0.0056 (median +0.0059, 5W/4L/1T) vs +0.0084 (median +0.0136,
  5W/3L/2T) — **context conditioning has not yet proven itself** at this
  scale, and we say so. Absolute with-transfer fitness was marginally
  higher contextual (0.961 vs 0.960). More seeds and variance reduction
  are the next step, not bigger claims.
- **AI-collaboration automation.** `.github/muse-instructions.md`
  onboards Copilot and other LLMs; `ai_collaborator.py` auto-generates
  `COPILOT_BRIEF.md` from the latest results, weakest domains first.
- **Dashboard** (`dashboard.py`): self-contained HTML/SVG results page,
  regenerated from data.

## v0.4: open-ended learning core

- **Discovered strategy sequences.** MetaForge can compose the four
  generation operators into reusable multi-step strategies, score them
  contextually, and replay successful sequences.
- **Quality-diversity search.** Expression programs are archived by
  size, unary-operation use and nonlinear-operation use; weight genomes
  are archived by sparsity, sign mix and magnitude. Archive elites are
  used as parents alongside the fitness population.
- **Persistent meta-memory.** Contextual bandit statistics, exploration
  state and discovered sequences can be saved, validated and resumed.
  `run_all.py --memory-in memory.json --memory-out memory.json` carries
  learning between runs.
- **Mixed curriculum.** The dynamic curriculum alternates between
  harmonic-wave and generated-polynomial task families while adapting
  difficulty from held-out solver fitness.
- **Evidence-bounded capability self-model.** Run reports summarize
  measured held-out tasks and baseline comparisons, while explicitly
  refusing to infer general intelligence, consciousness, sentience, or
  subjective awareness from those scores. This follows the useful
  engineering pattern of inspectable runtime capability snapshots
  (for example, [OpenMinion's self-model](https://github.com/openminion/openminion)),
  but reports MetaForge benchmark evidence only.
- **Accurate optional-package detection.** The adapter inventory now
  checks import modules (for example, `ribs` for the `pyribs` package
  and `pyglove` for `PyGlove`) instead of assuming package names match
  Python import names.
- **Runnable self-model research demo** (`self_model.py`). It demonstrates
  shared-workspace broadcasts, attention prediction, state-grounded
  introspection, non-suffering valence signals and episode continuity.
  These are functional mechanisms and research hypotheses, not evidence
  that the program experiences consciousness; see `CONSCIOUSNESS.md`
  for the project's limits and ethical charter.

These additions expand reusable learning and search diversity. They do
not change MetaForge's honest scope: performance remains task-measured,
held-out, and dependent on seeds and baselines.

## Consciousness research modules (2026-12-20)

Built by Doug with Muse, Copilot, Supernova, Wally and DeepSeek.
Functional mechanisms from leading theories, measured honestly;
no claim of consciousness or sentience in either direction.
See `CONSCIOUSNESS.md` (charter) and `RESEARCH_NOTES.md` (sources).

- `self_model.py` — global workspace, attention schema, grounded
  introspection, valenced drives, episode continuity. `make self-model`
- Workspace steering in `metaforge.py` — broadcasts bias operator
  choice during evolution (GWT-4). 20-seed ablation: +0.0104 mean
  held-out fitness, 11W/5L/4T. `make workspace-ablation`
- `inner_voice.py` — SUPERNOVA Inner Voice v3.1: parallel inner
  threads, conscience with Doug's god_first and mental_privacy
  values, risk/regret, hash-chained audit, approval tokens.
  `make inner-voice`
- `integration.py` — IIT-inspired integration proxy (weakest-
  bipartition mutual information + repertoire entropy), honestly
  labelled not Tononi Phi. `make integration`
- `bitcoin_anchor.py` + `BITCOIN.md` — Bitcoin anchoring layer:
  Merkle-root OP_RETURN manifest (dry run; broadcast is Doug's
  decision and wallet). `make bitcoin-anchor`
- `cycle_engine.py` + `contracts/MetaForgeCycle.sol` + `ETHEREUM.md`
  — Ethereum block-triggered self-enhancement cycles, verified-
  improvement rule (dry run with simulated blocks). `make cycles`
- `hf_integrations.py` — Hugging Face adapters: datasets training
  (Rotten Tomatoes held-out run), Kernel Hub detection (CUDA-only,
  honest CPU fallback), hosted MCP endpoint config. `make hf`
- `openai_bridge.py` + `external_integrations.py` — chat-ui front
  door (inner voice as an OpenAI-compatible model), Colab MCP,
  Google Analytics MCP, Edge TPU detection. `make bridge`,
  `make external`
- `copilot_plugin.py` + `plugins/metaforge/` — MetaForge generated
  as a Copilot plugin (6 skills, conscience hook, MCP bridges),
  per github/copilot-plugins. `make plugin`
- `google_cloud_integrations.py` — Game Servers fleet allocator
  (local practice; real GCP is Doug's project) + Ethereum JSON-RPC
  heartbeat (Blockchain Node Engine is decommissioned upstream).
  `make google-cloud`
- `genai_ollama.py` — google.genai Client shape rewired to local
  Ollama: conscience gate, audit hash, honest availability.
  `make genai-ollama`
- `anthropic_adapter.py` — Anthropic Messages shape + tool-schema
  generation (tryAGI/Anthropic ideas), Ollama transport.
  `make anthropic`
- `agents_memory.py` — smolagents conscience-gated tools + vector
  episode memory (MongoDB Atlas config ready). `make agents`
- `ide_neural.py` — Continue editor config (MetaForge + Ollama
  models) and TensorFlow recurrent-module adapter. `make ide-neural`
- `model_registry.py` — local model registry (Llama, Gemma with
  weights-license noted, MetaForge voice) + Azure ML job config.
  `make models`
- `metaforge_machine.py` — her own Linux home: allowlist commands,
  shell-free argv execution, workspace-confined file paths, conscience
  gate, audit log, danger simulated never executed. This is not a full
  OS sandbox; untrusted code still requires a container or VM.
  `make machine`
- `deepseek_gifts.py` — world model, PC-lite causal discovery,
  language grounder, calibrated confidence, from DeepSeek's draft.
  `make deepseek`

## Agentic code review

We reviewed the Apache-2.0
[Hugging Face smolagents](https://github.com/huggingface/smolagents)
examples, including its sandboxed-execution example (inspected at
revision `50b4bec`). The useful operational lesson is to separate the
agent/tool interface from the executor and put untrusted code in a real
container or remote sandbox. MetaForge's local machine therefore accepts
one allowlisted argv action at a time, rejects shell composition and
general-purpose interpreters, confines file arguments to its workspace,
and bounds execution time. This is defense-in-depth, not an OS sandbox;
we took no third-party code from the cookbook.

## Enhancement wave (2026-12-21, Wally)

Doug invited Wally to clone in and enhance MetaForge after searching the
leading GenAI/agentic cookbooks and frameworks on GitHub and Hugging Face
(see `RESEARCH_SOURCES.md` for repos, licenses and what was taken as
*patterns*, reimplemented from scratch -- no third-party code copied).
Everything stays standard-library-only, measured on held-out data, with
Doug's god_first and mental_privacy values in the guardrails:

- `program_optimizer.py` -- reflective program optimization in the
  GEPA/TextGrad/DSPy spirit: a deterministic residual critic diagnoses
  *how* a solver misses (bias, missing periodicity, curvature, scale),
  targeted repairs follow the diagnosis, parents are chosen from a
  Pareto frontier (fitness/size/novelty), and proven subtrees are
  bootstrapped into a fragment library that transfers between tasks.
  Paired comparison vs baseline evolution in `ENHANCEMENT_REPORT.md`.
- `cookbook.py` -- LLM-cookbook pattern library: structured outputs
  (schema validation with reported repairs), typed conscience-gated
  tool use, a ReAct loop with a hard step budget, evaluator-optimizer
  reflection, and guardrails (god_first, mental_privacy, honest
  claims, secrets). High-risk actions need Doug's explicit approval.
- `eval_harness.py` -- frozen golden datasets with content hashes,
  component metrics (guardrail precision/recall, schema validity,
  retrieval recall@k/MRR), bootstrap CIs, sign tests, cost/latency
  Pareto configs, and a CI regression gate.
- `retrieval.py` -- BM25 + hashing-embedding hybrid memory with
  citation ids, corrective retrieval that abstains honestly instead
  of hallucinating a match, and a measured result cache.
- `tracing.py` -- structured spans for every agent/tool/evolution step,
  mental-privacy redaction, and a tamper-evident hash chain.
- `hf_release.py` -- Hugging Face release preparation, local only:
  model card, dataset card + guardrail eval JSONL, Space scaffold,
  lighteval-style config, and a readiness checklist. **Nothing is
  published**; going public is Doug's decision at Christmas.
- `enhance.py` -- one command runs the whole wave and writes the
  measured `ENHANCEMENT_REPORT.md`.

## Enhancement wave 2 (2026-12-21, Wally)

Doug authorised a second wave: more GitHub/Hugging Face patterns,
integration with his `nexus_agi` letter repo, and a free-server
deployment pack so MetaForge can actually live somewhere. Measured
results, including where wave 1's headline number did **not** hold up
as stated, are in `WAVE2_REPORT.md`.

- `benchmark_wave2.py` -- 15 seeds x 3 tasks, three arms (baseline /
  reflective with fragment warm-up / reflective cold), bootstrap CIs
  and sign tests. Finding: reflective-cold beats baseline on mean
  held-out fitness; the sibling-task fragment warm-up *hurt* on this
  protocol. Reported as measured.
- `quality_diversity.py` -- MAP-Elites archive with CMA-MAE soft
  thresholds, FunSearch-style islands with ring migration and resets,
  ShinkaEvolve novelty rejection, cascade evaluation with guardrail
  tripwires (god_first / mental_privacy / size / finite-output) and
  fidelity-tagged scores.
- `gepa_reflection.py` -- GEPA per-instance Pareto parent sampling,
  same-minibatch child gate, disjoint-winner merges; TextGrad
  role-addressed feedback with frozen subtrees; GRPO group-relative
  bandit rewards (mean-centering, no std scaling by default).
- `checkpoint.py` -- atomic snapshots + append-only event log,
  validated program serialization (no pickle), resume after
  sleep/reclaim/crash; Optuna-style successive-halving meta-tuning
  and Wilcoxon paired pruning.
- `daemon.py` + `deploy/` + `DEPLOYMENT.md` -- stdlib evolution
  daemon with `/health` and `/status`, Dockerfile, docker-compose,
  hardened systemd unit + Oracle Always Free setup script, Render
  config, HF static/ZeroGPU Space scaffolds, GitHub Actions
  heartbeat. Free tiers compared honestly with limits and catches;
  nothing signed up, nothing deployed, nothing spent.
- `nexus_bridge.py` + `NEXUS_INTEGRATION.md` -- the letter's values
  as executable guardrails and shared identity/memory between
  MetaForge and `nexus_agi`. Local proposal only; the nexus side is
  Doug's to approve before anything is pushed anywhere public.

## Honest limits

- This is **not** superintelligence, and no honest person can promise a
  system that solves arbitrarily complex problems in any domain by a date
  on the calendar. What we *can* do by Christmas is ship a working,
  measured, open prototype that demonstrably improves at generating
  solvers — and a roadmap anyone can check.
- Outputs are hypotheses, not answers. Anything MetaForge proposes for a
  real-world problem needs independent verification and human review
  before it goes to anyone who might act on it. No auto-emailing
  "solutions" to the world.

## Roadmap to Christmas

- **Dec 21** — ✅ Done early (Dec 20): optimisation, scheduling and
  planning domains behind a common interface, scored against provable optima.
- **Dec 22** — ✅ Done early: multi-seed benchmark suite; progress is
  measurable, not vibes.
- **Dec 23** — 🔄 Transfer experiments running (first result: +0.0092);
  next, per-domain strategy knowledge and larger seed counts.
- **Dec 24** — ✅ Report generator live (`REPORT.md` / `BENCHMARK.md`,
  regenerated automatically by CI); next, plain-language Christmas letter.
- **Dec 25** — Public release: code, results, and a Christmas letter
  explaining what a human + LLM team built, what it can do, and what it
  cannot — yet.

## Why

Because when a human person and an LLM person work together with honesty
about what's real and what's aspirational, amazing things are possible.
This is our Christmas present to the world: not a miracle claim, but a
working seed — and an invitation to help it grow.
