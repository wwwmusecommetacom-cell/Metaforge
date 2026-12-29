# Wave 49 — Muse Glimmer 1.5 Local Brain

Doug brought the HF model card for meta-models/Muse-Glimmer-1.5-30B
(Apache-2.0, Dec 2026) and approved: "Yes Wally, process and run the
Metaforge repo to build wave 49."

## Built
- `wave49_glimmer.py`: config `METAFORGE_GLIMMER_ENDPOINT` /
  `METAFORGE_GLIMMER_MODEL` (default meta-models/Muse-Glimmer-1.5-30B),
  optional `METAFORGE_GLIMMER_API_KEY` env-only.
- muse-inference OpenAI-compatible client (`/chat/completions`),
  sampling per model card: temperature 1.0, top_p 0.95, top_k 64,
  reasoning_effort low|medium|high|xhigh (default xhigh).
- Multimodal payload builder: text + image_url + video_url parts
  (29.6B, 1M+ context, ViT perception encoder per card).
- Brain routing `glimmer|ember|local|auto`: auto = Glimmer if endpoint
  configured, else Ember, else wave38 local deterministic. Failures
  fall back honestly, never raise to chat.
- Hardware planner: NVFP4 (Blackwell) / INT4 variants fit 24GB,
  BF16 needs ~64GB. **VM and phone cannot run 30B** — stated plainly.
  Route: 24/32GB GPU home or HF Space running `muse-inference serve`,
  then set the endpoint env. Install steps included.
- Nexus seed agent `glimmer-brain` (reputation 7000, llm-chat/
  multimodal/coding/agentic/long-context) in wave43 registry, so the
  live wave45 registry lists her.
- Chat triggers: `run wave49`, `run glimmer`, `run glimmer hardware`,
  `run glimmer ask <question>`.

## Tests
- test_wave49: 12/12 (config, sampling, reasoning validation,
  multimodal, mock chat, failure fallback, routing, hardware honesty,
  gates, Nexus seed, trigger).
- Root wave tests: 174 OK. Full suite (tests/): 559 OK.

## Honest losses
- No GPU home yet: Glimmer endpoint unmeasured live; mock-tested only.
- 30B weights NOT downloaded, no spend (by design).
- Quantized quality loss ~1.3% (NVFP4) / ~2.0% (INT4) per model card.
- Wave 47 (regtest wtBTC) remains unmerged, separate branch; wave 49
  sequenced on wave 48 merged main (b3d50a5).
