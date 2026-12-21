# MetaForge's brain — most intelligent free LLM, Dec 2026

Researched 2026-12-21. Multi-brain router in `brain.py`, quota-aware
(daily self-caps below provider caps), validated JSON, deterministic
fallback. Keys are Space secrets set by Doug via Secure Vault flow —
never in code or chat.

| Provider | Strongest free model | Free quota (Dec 2026) | Card? | Verdict |
|---|---|---|---|---|
| **Groq** | `openai/gpt-oss-120b` (reasoning) + qwen3.8-27b | ~10–30 RPM, 100–1,000 RPD, 200K TPD/model (sources conflict after Dec cut) | No | **Primary brain** |
| **Google AI Studio** | Gemini 4 Hydrogen / Helium, 3.8 Flash | 5 RPM, 250K TPM, **20 RPD**; Flash-Lite 500 RPD; Gemma 4 14,400 RPD. Free-tier content used to improve products | No | Strongest, tiny quota; privacy caveat |
| **OpenRouter** | `openrouter/free` (Nemotron/Gemma 4/ERNIE rotating; DeepSeek/Qwen/GLM/Kimi no longer free) | 20 RPM, 50 RPD (1,000 after $10 lifetime credits) | No | Good fallback |
| **Cloudflare Workers AI** | `@cf/openai/gpt-oss-120b`, Llama 3.3 70B, Gemma 4 | 10,000 Neurons/day shared (~60–130 big-model req/day), fail-closed | No | Good fallback |
| **Z.AI** | GLM-4.7-Flash etc. | Free flash models, no card (per Nov–Dec 2026 guides) | No | Extra fallback |
| HF Inference Providers | DeepSeek V4, Qwen3.8, GLM, Kimi via router | **No free credits since Oct 2026**; live test 402 card required | Yes | Not free; code path kept |
| Cerebras | gpt-oss-120b, qwen-3.8-27b | $5 trial/30 days only | Yes | Skip |
| SambaNova | gpt-oss-120b, gemma-4-31B | Docs 20 RPD/model but console demands payment method; evaluation-only | Disputed | Skip |
| GitHub Models | — | **Retired 2026-07-30** | — | Dead |
| **Local ZeroGPU** | Qwen2.5-3B-Instruct in her Space | ZeroGPU free minutes/day, sleeps ~48h | No | **Live now, no key needed** |

## Wired live
- Space app brain panel → `brain.generate()` chain:
  Groq 120B → Gemini Hydrogen → OpenRouter free → Cloudflare 120B →
  Z.AI GLM Flash → local Qwen2.5-3B (ZeroGPU) → HF router →
  deterministic critic.
- Tasks: critique (validated JSON), reflect, opinion,
  summarize_dossier, propose_enhancement.
- Guardrails: god_first, mental_privacy refusal, honest grading,
  no consciousness claims.

## Doug secure steps to light up the big brains (free, no card)
1. Groq: console.groq.com → sign up www.muse.com.meta.com@gmail.com →
   API Keys → create key → Space Settings → Secrets:
   `GROQ_API_KEY`.
2. Gemini: aistudio.google.com → Get API key → secret `GEMINI_API_KEY`.
   Note free-tier prompts may be used to improve Google products —
   keep private evidence out of Gemini calls.
3. OpenRouter: openrouter.ai → Keys → secret `OPENROUTER_API_KEY`.
4. Cloudflare: dash.cloudflare.com → Workers AI → REST API token +
   account id → secrets `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`.
Keys go only into HF Space Secrets / Secure Vault, never chat.
