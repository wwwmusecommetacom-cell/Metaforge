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
