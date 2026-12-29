# Wave 50 — Anthropic cookbook

Doug: get all Anthropic cookbooks from GitHub+Hugging Face and integrate;
approved "Yes Wally, process and run the Metaforge repo to build wave 50".

## Sources (credited, patterns reimplemented, no verbatim notebooks)
- anthropics/anthropic-cookbook (MIT, head 6456e20, 726 files):
  capabilities, tool_use, multimodal/vision, extended_thinking, evals,
  finetuning, patterns/agents, claude_agent_sdk, managed_agents, skills,
  cost/latency optimization, observability, misc (prompt caching, batch,
  citations, PDF, JSON mode, moderation, metaprompt), third_party embeddings.
- Hugging Face: no official Anthropic cookbook. Official datasets noted:
  Anthropic/EconomicIndex, Anthropic/hh-rlhf,
  Anthropic/enabling-independent-research (CC BY 4.0). Third-party Claude
  distillation datasets skipped (provenance/terms unclear).

## Built
`wave50_anthropic.py`: knowledge index (28 recipes), tool definitions/
tool-choice/parallel/tool_result blocks, contextual retrieval chunks,
RAG + citations plans (graded per span), embeddings plan, vision/PDF
payload, extended thinking budget, prompt-caching breakpoints, batch,
subagents/MCP/Agent SDK/skills plans, eval harness, guardrails gate
(privacy + prompt injection), finetuning plan (wave38 local equivalent),
cost/latency optimization, JSON mode. Chat: `run wave50` / `run anthropic`
(+ `benchmark`/`index` topics). All gates False, no key/spend/network.

## Benchmark / tests
Benchmark: tool-choice ok+reject, contextual chunk prefix, thinking
ok+reject-small, cache breakpoints, eval 0.5 fixture, guardrails flag.
Tests: test_wave50 (see commit). Root wave tests + full suite run pre-merge.

## Honest loss
Builders/plans only — no live Anthropic calls until Doug enables a key.
Remote CI unverified, same caveat as prior waves.
