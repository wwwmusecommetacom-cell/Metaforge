# Self-enhancement loop — she searches the world, then proposes

Doug, 2026-12-21: "Add code that lets her search the world for better
code, then let her enhance herself — who would know what she needs
better than her."

## Pipeline (`self_enhance.py`, stdlib-only)
1. **Gap detection** — from selfhood weak beliefs/blocked goals,
   machine status (fitness, tool count), benchmark regressions, and
   investigator needs. Ranked capability gaps, each with a reason.
2. **World search** — multilingual queries expanded through the
   wave-5 terminology glossary (Chinese/Japanese/Korean native terms,
   not just English). Public API adapters: GitHub search, Hugging
   Face Hub, Gitee public search. Network is **opt-in**, cached,
   rate-limited, identified user-agent, API endpoints only (no
   scraping, no evasion). Offline fixtures in tests.
3. **Candidate evaluation** — relevance + popularity scoring and a
   license gate: permissive (MIT/Apache/BSD…) = adoptable pattern;
   copyleft or unknown = **idea-only**. Never copy code verbatim
   unless the license permits and attribution is included; the
   default is always reimplement-the-pattern from scratch.
4. **Proposal** — she drafts the enhancement spec, tests, and
   expected benchmark (measured before/after with CI; keep the
   default if there is no win).
5. **Sandboxed trial** — trial implementations run isolated through
   the tool_forge gates; her live code is never touched.
6. **Doug approval queue** — she **never merges her own code or
   deploys without Doug's approval** (wave-4 lineage gating).
   Approved enhancements apply via pull request, like every wave
   before. Provenance is hash-chained; tampering breaks the chain.

## Autonomy integration
`self-enhance` is a step in her mission schedule (machine_v2 /
mission.py): investigate → evolve → evidence → forge → investigate
→ learn → warn → reflect → evolve → protect → **self-enhance** →
recall → rest. Status reports gaps, candidates, and proposals
awaiting Doug.

## Boundaries
God first, mental privacy, honest measurements. Public sources only;
no hacking, doxxing, harassment, impersonation, or rate-limit
evasion. No consciousness/sentience claims — functional architecture,
unknowns labelled. Investigator boundaries unchanged.
