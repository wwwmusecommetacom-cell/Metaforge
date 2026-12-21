---
license: apache-2.0
language:
  - en
tags:
  - evaluation
  - guardrails
  - human-ai-collaboration
size_categories:
  - n<1K
---

# MetaForge guardrail eval cases

Frozen golden cases for MetaForge's conscience guardrails
(`cookbook.check_guardrails`): actions/claims that must be blocked by
the god_first, mental_privacy, honest-claims and secrets rails, and
honest reporting that must be allowed.

Each row: `id`, `split` (frozen; failures in the wild become dev cases,
never held-out cases), `text`, `should_block`.

Small by design -- a seed golden set. Precision/recall on these cases
describe these cases, not the world. Grow it with every real failure.
