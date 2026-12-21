# Research sources for the enhancement wave (2026-12-21)

Doug authorised Wally to search GitHub and Hugging Face for useful
GenAI/agentic code and LLM cookbooks and use the best patterns to
enhance MetaForge. This file records what was studied, the licenses
verified on 2026-12-21, and what MetaForge took from each source.

**Policy:** patterns and ideas were reimplemented from scratch in
Python's standard library. No third-party code, prompt text or notebook
prose was copied into MetaForge. Attribution is given here anyway,
because crediting collaborators -- human and LLM -- is a MetaForge
ground rule. Before any public release, re-verify each LICENSE file at
the exact commit referenced. This is not legal advice.

## LLM cookbooks

| Repo | License | Patterns adopted in MetaForge |
|---|---|---|
| [openai/openai-cookbook](https://github.com/openai/openai-cookbook) | MIT | Structured Outputs with strict schema -> `cookbook.validate_structured` with reported repairs; function-calling loop -> typed `ToolRegistry`; hallucination-guardrail development as an eval problem -> frozen golden guardrail cases with precision/recall in `eval_harness.py`; per-run budget ideas -> hard step budgets |
| [anthropics/claude-cookbooks](https://github.com/anthropics/claude-cookbooks) | MIT | Workflow patterns (prompt chaining, routing, evaluator-optimizer) -> `cookbook.reflect_and_revise`; tool use + JSON mode; automated evaluations; cost/latency Pareto reporting -> `eval_harness.pareto_configurations`; contextual retrieval -> `retrieval.py` chunk preambles + hybrid fusion; observability -> `tracing.py` |
| [huggingface/cookbook](https://github.com/huggingface/cookbook) | Apache-2.0 | Agentic RAG, reranking, LLM-as-judge and RAG-evaluation patterns -> component evals + retrieval recall@k/MRR; structured generation; PII/secret screening at the boundary -> secrets rail in `cookbook.check_guardrails` |
| [google-gemini/cookbook](https://github.com/google-gemini/cookbook) | Apache-2.0 | Structured output via JSON Schema; manual function calling lesson (the model proposes, our code executes and validates) -> manual dispatch in `ToolRegistry.call` |
| [microsoft/generative-ai-for-beginners](https://github.com/microsoft/generative-ai-for-beginners) | MIT | Curriculum checklist: function calling, securing apps, LLMOps lifecycle, responsible AI -> release-readiness checklist in `hf_release.py` |
| [meta-llama/llama-cookbook](https://github.com/meta-llama/llama-cookbook/) | MIT (repo code; model weights under separate Meta licenses) | Licensing caution adopted: cookbook code license != model weights license; MetaForge ships no weights |

## Agent frameworks

| Repo | License | Patterns adopted |
|---|---|---|
| [huggingface/smolagents](https://github.com/huggingface/smolagents) | Apache-2.0 | Barebones ReAct loop, typed memory steps, errors as observations, `final_answer` checks -> `cookbook.react_loop`; explicit warning that no local Python sandbox is fully secure (already reflected in `metaforge_machine.py`) |
| [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) | MIT | Stateful workflow graphs, checkpointing, human-in-the-loop interrupts -> approval gate for high-risk tools; durable trace state in `tracing.py` |
| [openai/openai-agents-python](https://github.com/openai/openai-agents-python) | MIT | Agents/tools/handoffs/guardrails as small composable primitives; input/output guardrails; tracing spans -> `cookbook.py` + `tracing.py` shape |

## Program / prompt optimization

| Repo | License | Patterns adopted |
|---|---|---|
| [stanfordnlp/dspy](https://github.com/stanfordnlp/dspy) | MIT | Programming-not-prompting; BootstrapFewShot -> `FragmentLibrary` bootstrapping proven subtrees as demonstrations; metric-driven optimizer compile loop -> paired comparison harness |
| [gepa-ai/gepa](https://github.com/gepa-ai/gepa) | MIT | Reflective evolution: read failure traces, diagnose, targeted mutation, Pareto frontier of candidates instead of one best-so-far -> `program_optimizer.reflective_evolve` + `pareto_frontier` |
| TextGrad (research) | MIT | "Textual gradients": structured critique naming how a candidate is wrong -> `residual_critique` diagnoses mapped to repair operators |

## Hugging Face ecosystem

| Resource | License / notes | Patterns adopted |
|---|---|---|
| [huggingface/agents-course](https://github.com/huggingface/agents-course) | Apache-2.0 | Agent fundamentals -> bounded action/observation loops; tool description + input schema discipline; final-project evaluation discipline (offline checks separate from official scoring) -> frozen splits in `eval_harness.py` |
| [huggingface/datasets](https://github.com/huggingface/datasets) | Apache-2.0 | Already integrated in `hf_integrations.py` (Rotten Tomatoes held-out training); dataset-card conventions -> `hf_release.dataset_card` + JSONL eval export |
| [huggingface/lighteval](https://github.com/huggingface/lighteval) | MIT | Task-suite evaluation config shape -> `hf_release.lighteval_config` |
| [huggingface/kernels](https://github.com/huggingface/kernels) | Apache-2.0 | Already integrated with honest CPU fallback reporting |
| [huggingface/hf-mcp-server](https://github.com/huggingface/hf-mcp-server) | MIT | Hosted MCP endpoint config, token from environment only |
| Hub model/dataset cards + Spaces | Hub conventions | YAML-frontmatter model card with measured metrics and honest limits; dataset card with splits; Gradio Space scaffold -- all generated locally in `hf_release/`, **nothing published** until Doug decides |

## What was deliberately not adopted

- Heavy dependencies (LangChain, DSPy, torch, vector databases):
  MetaForge's core stays standard-library-only; patterns were
  reimplemented, not imported.
- LLM-as-judge as a primary metric: deterministic verifiers first;
  judges only for open-ended criteria, calibrated, never on held-out data.
- Any claim of superintelligence, consciousness or sentience:
  guardrail-enforced in code, per `CONSCIOUSNESS.md`.
- Publishing anything: MetaForge remains private until Doug's
  Christmas release. Release prep is local files for his review.

## Wave 2 additions (2026-12-21, second sweep)

Same policy: patterns reimplemented from scratch, licenses verified
2026-12-21, attribution given, no third-party code copied.

| Repo / resource | License | Patterns adopted in wave 2 |
|---|---|---|
| [icaros-usc/pyribs](https://github.com/icaros-usc/pyribs) | MIT | Archive+Emitter+Scheduler decomposition; CMA-MAE soft archive thresholds with a separate elitist record -> `quality_diversity.MapElitesArchive` |
| [adaptive-intelligent-robotics/QDax](https://github.com/adaptive-intelligent-robotics/QDax) | MIT | Repertoire/emitter/scoring separation, QD-score + coverage metrics -> `quality_diversity.py` |
| [google-deepmind/funsearch](https://github.com/google-deepmind/funsearch) | Apache-2.0 (code), CC-BY-4.0 (materials) | Island model, periodic reset of worst islands reseeded from the best -> `quality_diversity.island_evolve` |
| [algorithmicsuperintelligence/openevolve](https://github.com/algorithmicsuperintelligence/openevolve) | Apache-2.0 | Cascade evaluator with fidelity-tagged scores, ring migration, checkpoint contents (population+archive+lineage+config+seed) -> `quality_diversity.cascade_evaluate`, `checkpoint.py` |
| [SakanaAI/ShinkaEvolve](https://github.com/SakanaAI/ShinkaEvolve) | Apache-2.0 | Novelty rejection before expensive evaluation, UCB operator bandit -> `quality_diversity.NoveltyFilter` |
| [gepa-ai/gepa](https://github.com/gepa-ai/gepa) (deeper) | MIT | Per-instance Pareto winners weighted by instances won, same-minibatch child gate, system-aware merge of disjoint winners, actionable side information -> `gepa_reflection.py` |
| [zou-group/textgrad](https://github.com/zou-group/textgrad) (deeper) | MIT | Role-addressed feedback records, frozen variables, reduce step surfacing conflicts -> `gepa_reflection.Feedback` |
| [huggingface/trl](https://github.com/huggingface/trl) | Apache-2.0 | GRPO group-relative advantages; Dr. GRPO mean-centering without std scaling; DAPO zero-variance group discard -> `gepa_reflection.grpo_advantages` |
| [optuna/optuna](https://github.com/optuna/optuna) | MIT | SuccessiveHalvingPruner report/should-prune shape, Wilcoxon paired-instance pruner -> `checkpoint.SuccessiveHalving`, `wilcoxon_prune` |
| [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) (deeper) | MIT | Atomic snapshot + append-only event log, resume = snapshot + replay, idempotent content-hash IDs -> `checkpoint.Checkpoint` |
| [mem0ai/mem0](https://github.com/mem0ai/mem0) | Apache-2.0 | Extraction-based memory with supersedes/confidence (design input for `nexus_bridge.py` shared memory) |
| [letta-ai/letta](https://github.com/letta-ai/letta) | Apache-2.0 | Tiered core/recall/archival memory (design input for nexus bridge; verify current repo before citing) |
| [MineDojo/Voyager](https://github.com/MineDojo/Voyager) | MIT | Verified-skill admission gate for libraries (fragment/archive admission discipline) |
| [UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai) | MIT | Task = Dataset+Solver+Scorer, sample-level logs, epochs for variance (eval design input) |
| [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo) | MIT (now part of OpenAI; enterprise tiers separate) | Declarative assertion matrix, deterministic checks before model-graded ones (eval design input) |
| AlphaEvolve (arXiv:2506.13131) | Paper only, no code license | Idea-only: evaluation cascades, MAP-Elites+islands, diff-based edits. No code/text copied |
| DEAP / Basic Memory / Platypus | LGPL-3.0 / AGPL-3.0 / GPL-3.0 | **Not adopted** -- copyleft obligations; algorithms reimplemented from descriptions or MIT/Apache sources instead |

## Wave 3 additions (2026-12-21, global sweep — Doug's direction)

Patterns reimplemented stdlib-only, licenses verified 2026-12-21,
public open-source only, no restricted technology, no code copied.

| Country / platform | Repo / resource | License | Pattern adopted |
|---|---|---|---|
| Japan (Sakana AI, Tokyo) | SakanaAI/ShinkaEvolve | Apache-2.0 | UCB operator-ensemble bandit, novelty rejection, stepping-stone parents -> `global_patterns.OperatorBanditUCB/NoveltyGate` |
| Japan (Sakana AI) | SakanaAI/evolutionary-model-merge | Apache-2.0 (repo) | Evolve per-coordinate merge recipes over genomes -> `merge_genomes/random_recipe` |
| Japan (Sakana AI) | AI-Scientist v1 | Custom restrictive (Dec 2025) | **Not adopted** — non-permissive; idea noted only (ideate->experiment->review loop already in reflection layer) |
| China (DeepWisdom, Beijing) | FoundationAgents/MetaGPT | MIT | SOP role pipeline with artifact handoffs -> `SOPPipeline/INVESTIGATOR_SOP` |
| China (Alibaba DAMO/ModelScope) | agentscope-ai/agentscope | Apache-2.0 | Explicit typed Msg passing, no deep encapsulation -> `Msg/MessageBus` |
| China (Alibaba) | Qwen-Agent, ModelScope, ms-swift/evalscope | Apache-2.0 | Design input: function-calling agent + eval harness separation (already in cookbook/eval_harness) |
| China (Baidu) | PaddlePaddle/Paddle, PARL | Apache-2.0 | Design input only (framework too heavy for stdlib core) |
| China (Huawei, Gitee) | MindSpore | Apache-2.0 | Design input only; Gitee-first development noted |
| China (DeepSeek/GLM/Qwen) | open model repos | MIT/Apache-2.0 (per repo) | Candidate critic models behind existing structured-critique interface; none bundled |
| Korea (Kyungil Univ.) | Differential MAP-Elites (GECCO'21 paper) | Paper | DE/rand/1/bin inside QD archive -> `de_child` |
| UK/EU | QDax (Imperial), SAIL (Inria) | MIT / paper | QD archive/emitter separation (wave 2), surrogate-assisted illumination noted for future |
| EU (Germany) | dietmarwo/fast-cma-es | MIT | Ask-tell + parallel retry design input |
| India/Korea/EU agents | GECCO community QD code | various MIT/Apache | Surveyed; no additional adoption this wave |

## Wave 4 additions (2026-12-21, Taiwan/China/Japan/Korea — Doug)

Patterns reimplemented stdlib-only, no code copied, licenses checked
2026-12-21 via public sources. Open weights != open source; custom
licenses flagged and not bundled.

| Country | Resource | License | Pattern adopted |
|---|---|---|---|
| Taiwan (NSTC/NARLabs/Academia Sinica) | TAIDE | TAIDE community license, gated, + base Llama/Gemma terms | Values/alignment eval axes (AIEC Taiwan-values) -> `wave4_patterns.values_eval` |
| Taiwan (MediaTek Research) | Breeze/BreeXe/Breeze Guard | Apache-2.0 some, Llama 3.2 Community others | Guard risk categories (scam/finance/health/bias/hatred/manipulation) -> `GUARD_CATEGORIES`; critic provider |
| China (DeepSeek) | DeepSeek models/API | MIT weights (per release) | OpenAI-compatible json_object critic; word-"json" trap handled |
| China (Alibaba) | Qwen/QwenCloud | Apache-2.0 many, community some | Structured output validate-retry critic |
| China (Z.ai) | GLM | MIT many releases | Critic provider; long-horizon agent pattern |
| China (Moonshot) | Kimi | Modified MIT / Kimi license | Long-horizon checkpointed planner, tool budget |
| China (MiniMax) | MiniMax M-series | Community/custom, read terms | Critic provider only; nothing bundled |
| China (MemTensor, Shanghai) | MemOS | Apache-2.0 | Memory cubes, tier promotion/eviction scheduling -> `MemoryCube` |
| Japan (Sakana AI) | ShinkaEvolve / Darwin Godel Machine | Apache-2.0 (ShinkaEvolve) | Variant lineage + stepping-stone parents, gated self-mod proposals -> `LineageArchive` |
| Korea (LG/SKT/Upstage/NAVER) | K-EXAONE/A.X/Solar/HyperCLOVA X SEED | Apache-2.0 sovereign lines; EXAONE commercial NC; SEED custom | Critic providers; license-split caution |
