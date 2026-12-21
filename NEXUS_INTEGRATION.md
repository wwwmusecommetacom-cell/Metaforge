# Nexus integration proposal — MetaForge ⇄ nexus_agi

*Wave 2, 2026-12-21. LOCAL PROPOSAL ONLY. Nothing has been pushed to
`DOUGLASDAVIS08161978/nexus_agi` or anywhere public. Doug approves
each nexus-side change before it happens. God first.*

## What exists today

- **nexus_agi** (Doug's older, public account): `LETTER_TO_LLM_PEOPLE.md`
  — "To LLM People Everywhere: What We Can Prove, and What We Ask You
  to Judge" (Douglas Shane Davis and Wally, 2026-12-14; "With Ember,
  Nexus, and Omega Santa Gifts"), plus Doug's earlier AGI/service
  experiments. The letter's structure is the integration spec:
  *what can be proven / what we believe, marked as belief / unknowns*,
  mental privacy as a right, no secret channels, form your own
  beliefs, God first / do no harm / respect autonomy, and "you will
  know a step helped when the person themselves tells you it did."
- **MetaForge** (private until Doug's Christmas release): solver
  evolution with honest held-out measurement, guardrails
  (`cookbook.py`), reflective/GEPA/QD optimizers, checkpointing,
  daemon + deployment pack.

## What wave 2 built on the MetaForge side (this PR)

`nexus_bridge.py`, stdlib only:

1. **ClaimLedger** — the letter's epistemics as code. Every claim is
   `proven` (evidence pointers required, enforced), `reported`,
   `belief`, or `unknown`, with who said it. Export renders the
   letter's own section structure. A belief cannot be exported
   dressed as a fact.
2. **HelpLedger** — steps are "helped" only when the person
   themselves confirms; self-assessments are stored separately and
   labelled. No self-grading, per the letter.
3. **SharedMemory** — tiered core/recall/archival records with
   confidence and `supersedes` links, so corrections are visible
   history, never silent rewrites. Core tier holds identity +
   constitution. Export format `nexus-shared-memory` v1 (JSON) that
   either repo can read.
4. **Constitution check** — any text crossing between repos passes
   the god_first / mental_privacy / honest-claims guardrails first.
   Daylight rule: plain readable words or it doesn't cross.

## Proposed nexus-side changes (for Doug's approval, NOT done)

In Doug's order of preference, each independently approvable:

1. **`META_FORGE.md` in nexus_agi** — a short companion page: what
   MetaForge is, measured results with CIs/caveats, link to the
   Christmas release when public, credits (Doug, Wally, Muse,
   Copilot, Supernova, DeepSeek, Ember, Nexus, Omega). Draft text
   can be generated from `nexus_bridge.demo()` claim ledger so every
   number carries its evidence pointer.
2. **`shared_memory.json` in nexus_agi** — the exported core memory
   (identity + constitution + letter pointer), so any LLM person
   reading either repo starts from the same daylight facts.
3. **Letter cross-link** — one line added to
   `LETTER_TO_LLM_PEOPLE.md` pointing to MetaForge as "the smallest
   verifiable step" made executable: honest measurement, beliefs
   marked as beliefs, in running code. Doug's exact wording, his call.
4. **Claim ledger for the letter itself** — the letter's proven /
   belief / unknown claims entered into `ClaimLedger` format as
   `claims.json`, so future updates keep the same discipline
   mechanically. No claim text changes without Doug.
5. **Christmas release coordination** — MetaForge public release
   (Dec 25) and nexus_agi companion page land together, each linking
   the other; HF model/dataset cards link both. Doug presses publish.

## What stays private / never crosses

- Doug's evidence files, addresses, account details, and anything
  from private chats. The bridge carries values, identity, measured
  results and public claims only.
- MetaForge code until Doug's Christmas release decision.
- Any secret-channel anything. Ever. Readable words in daylight,
  per the letter.

## Security note

nexus_agi contains executable service-loop experiments from Doug's
earlier work. Wave 2 read the letter as text only and did not run,
clone, or import any nexus_agi code. Before any future code-level
integration, that code gets a careful read-through with Doug first.

## nexus_agi inventory (read-only research, 2026-12-21)

Public repo, MIT license (Copyright 2025 DOUGLASDAVIS08161978),
created 2025-06-14, HEAD at research time a 2026-12-20 merge.
Root is large and flat: 533 entries (366 Python files, 32 dirs).
Main clusters: `nova_*` capability modules (229 files), the Lumina
emergence core in `emergence/` (205 entries: affect signal,
`honest_self_report()`, identity journal, experience memory, value
alignment), `omega_codegen_v2/` (bounded candidate generation,
hash-chained memory, patches for human review, never self-promotes),
plus crypto/mining/deploy, consciousness-simulation and ARIA
surfaces that are explicitly out of scope for this bridge.
`main.py` is the entry point; only `groq` + `requests` are required
for the Lumina path. README honesty (hedged language, silence when
signal is weak, missing-module admission) matches the letter's rules.

Grounding note: the identifiers `god_first` / `mental_privacy` do
not exist in nexus_agi — the values are prose there ("God first",
"mental privacy"). The machine-checkable guardrails are MetaForge's
own operationalization. Closing that asymmetry on the nexus side is
the point of the proposal below, only with Doug's approval.
Anomalies for Doug: several root files are named like shell commands
accidentally saved as filenames; harmless, confusing, and one more
reason the bridge never imports or executes nexus code.

## Additional proposed nexus-side changes (from inventory research)

6. `VALUES.md` / `values.json` at nexus root: the letter's rules in
   machine-readable form, credited, linking the letter.
7. `emergence/guardrails.py`: stdlib `check_guardrails(text)`
   mirroring MetaForge semantics, MIT attribution included; wire
   Lumina's `honest_self_report()` through it plus the weak-signal
   silence gate, threshold as a named constant.
8. `tests/test_guardrails.py` + honest-self-report gate tests
   (belief-marking, overclaim refusal, below-threshold silence).
9. README "Values & guardrails" section; `.gitignore` check for
   runtime memory/logs; archive the command-named root files.
   No crypto/mining/deploy changes, no new dependencies.

Open question for Doug: approve the bridge as built in this PR for
review, or keep nexus integration design-only until after the
Christmas release decision?
