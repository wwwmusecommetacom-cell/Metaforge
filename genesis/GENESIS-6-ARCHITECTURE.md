# Genesis 6.0 architecture and integration decisions

## System roles

- **Genesis UI and local API:** operator workbench, approval records, canonical portable memory, learning observations, resource status and checkpoint inventory.
- **OpenMinion:** optional external-to-Genesis (but local to the device) agent runtime. It owns model-provider configuration, sessions, agent execution and tool policy.
- **Memory vault:** `genesis-data/pltms.json` is the canonical portable project-memory store. Browser local storage is an offline cache. The separate browser notebook is bounded experiment telemetry, not a second authoritative memory vault.
- **Learning ledger:** `genesis-data/learning.json` records objective, prediction, outcome, feedback and score. It is evidence for later evaluation, not an optimizer or model-training pipeline.
- **Continuity:** checkpoints snapshot the event memory, approvals, PLTMS and learning ledger. The operator initiates checkpointing; restore is not automatic.

## OpenMinion boundary

Genesis connects to OpenMinion only through HTTP on a loopback address. The URL is validated at process startup and must use HTTP with a loopback hostname, no credentials, no path, query or fragment. Requests have bounded timeouts and redirects are rejected.

The bridge checks `/v1/health`, `/v1/runtime/posture`, and `/v1/tools/exposure`. A turn is disabled unless `GENESIS_OPENMINION_ALLOW_TURNS=true`; the operator must also attest per turn in the UI. Genesis sends `forced_tools: []`, `deliver: false`, and a bounded turn timeout. The empty forced-tool list is not treated as a sandbox guarantee. OpenMinion's own effective permission policy remains authoritative and must be reviewed independently.

The Genesis local API is unauthenticated and binds to `127.0.0.1`. This is suitable only for a single-user local prototype. Do not expose either service to a LAN, public address, reverse proxy or shared device. A production design would need authenticated local IPC, CSRF protection, stricter browser-origin policy, rate limits, secret management, process isolation and an independent security review.

## Data integrity

PLTMS records use UUIDs, UTC timestamps, category, importance, content, previous hash and SHA-256 digest. The server verifies the complete chain before accepting replacement data. This detects accidental or partial edits; it does not encrypt data or authenticate a chain against an attacker able to rewrite the full data directory.

The browser migrates a valid existing PLTMS 1.0 cache into an empty server vault. When a non-empty server vault exists, it is canonical and supersedes the local cache. Conflicting imports are rejected rather than silently merged.

Checkpoints include PLTMS and learning data. Their SHA-256 digest detects changes to the snapshot file. It is not a signed backup or protection against an attacker who can rewrite both the snapshot and its metadata.

## Learning and evaluation

Each learning observation captures an objective, prediction, observed outcome, operator feedback and 1–5 score. A fixed local evaluation suite checks core invariants, memory-chain validity, council behavior and integration guards. Low scores can guide the next human-designed experiment; Genesis does not automatically modify prompts, weights or source code.

## Explicitly not implemented

- No consciousness, subjective experience, AGI or superintelligence claim.
- No hidden persistence, self-replication, shutdown evasion or autonomous recovery.
- No autonomous source-code edits or self-approval.
- No automatic checkpoint restore.
- No guarantee that a connected OpenMinion instance is safe merely because its health endpoint responds.
