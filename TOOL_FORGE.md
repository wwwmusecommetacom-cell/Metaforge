# Tool Forge — MetaForge creates the tools she needs

Doug's authorization, 2026-12-21: *"Give her code that lets her create
any tool she needs and use it too"* — and *"the bigger her family and
knowledge base, the more intelligent and capable she will be."*

## What she can do

`tool_forge.py` lets MetaForge author new tools (pure Python
functions) from specs or templates, verify them, register them, and
use them — including through `cookbook.ToolRegistry`. When a solver
or the investigator hits a capability gap, `forge_from_gap()` proposes
a tool, tests it, registers it, and logs provenance (who / what /
when / why / parent task).

`knowledge_base.py` grows her family and knowledge base: sourced,
license-tagged ingestion with citation ids and honest abstention,
plus a family registry (Doug, Wally, Muse, Copilot, Supernova,
DeepSeek, nexus_agi, MetaForge) over tiered shared memory where
corrections supersede visibly — never silent rewrites.

## Safety model — every gate, in order

1. **Guardrails** (`cookbook.check_guardrails`): god_first,
   mental_privacy, secrets, honest claims screen name/description/why.
2. **AST static-analysis gate**: imports only from
   `math/statistics/json/re/collections/itertools/datetime`; no
   dunder/private attribute access; no `open/eval/exec/__import__/
   os/sys/subprocess/network` names; no classes, decorators, globals;
   ≤120 lines, ≤450 AST nodes.
3. **Risk classification**: network, file-write, sending, publishing,
   deleting, payment, or credential tools are **never
   auto-registered**. Even fully verified, they enter Doug's approval
   queue and cannot run until Doug approves that exact tool
   (`forge.approve(name)`), mirroring the investigator send queue.
4. **Sandboxed verification**: author tests + held-out tests +
   property checks (deterministic, output_jsonable, output_bounded,
   does_not_mutate_input) run in a subprocess with restricted
   globals, an allowlist-only import hook, CPU/memory resource
   limits, wall-clock timeout, 64 KB output cap, deterministic seed.
   No tests → no registration. Any failure → rejection, recorded.
5. **Hash-chained registry**: registrations, rejections, approvals
   and calls append to a SHA-256 chain with provenance; versioning is
   `name@vN`; silent edits break `verify_chain()`.

Registered tools always execute through the sandbox — including when
bridged into the cookbook registry, where approved high-risk tools
keep `risk="high"` so per-call human approval still applies.

## Doug approval flow

```python
forge.status()          # registered + awaiting_doug_approval
forge.approve("name")   # Doug approves one exact queued tool
```

Nothing high-risk runs before that approval. There is no auto-send,
auto-publish, or auto-approve path in the code.

## Benchmark (measured 2026-12-21, `python3 tool_forge.py`)

Forged and registered 3 tools — `residual_analyzer` (fitness 0.9714),
`contract_award_aggregator` (0.9698), `timeline_deduplicator`
(0.9750) — all tests, held-out tests and properties passing in the
sandbox.

Task: deduplicate a timeline with 20 true duplicate pairs differing
in case/punctuation. Baseline exact-match dedup: removed 0, **F1
0.0**. With the forged `timeline_deduplicator`: removed 20, **F1
1.0**. Improvement **+1.0 F1** on this labeled task (small, synthetic,
labelled as such — a capability demonstration, not a general claim).

## Honest scope

This is gated self-extension, not unbounded autonomy and not a claim
of general intelligence or consciousness. A tool that cannot pass
the gates does not run; a capability with no template returns
`no_template` until an author (LLM or human) proposes a spec with
tests. The gates, not the author, decide what runs.
