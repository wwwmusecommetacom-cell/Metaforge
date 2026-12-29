# Genesis 6.0 — OpenMinion-connected cognitive workbench

Genesis 6.0 builds on the Genesis 5.0 local-first workbench. It adds an optional bridge to the official OpenMinion runtime, a server-backed canonical portable-memory vault, an auditable prediction/outcome/feedback ledger, and checkpoints that include both memory and learning records.

## Run Genesis in Android Termux or desktop Node.js

Requirements: Node.js 18+ (Genesis itself uses built-in modules only).

```sh
cd ~/genesis-6.0
node --check genesis-server.cjs
node genesis-server.cjs
```

Open `http://127.0.0.1:8765`. Stop the server with `Ctrl+C`. Genesis binds to loopback only.

## OpenMinion integration

OpenMinion is an optional, separately installed Python runtime. Genesis does not vendor or install it automatically. The bridge uses OpenMinion's documented local HTTP API (`/v1/health`, `/v1/runtime/posture`, `/v1/tools/exposure`, and `/v1/turn`). See [OPENMINION-INTEGRATION.md](OPENMINION-INTEGRATION.md).

Genesis defaults to:
- OpenMinion URL: `http://127.0.0.1:18789`
- Turn submission: **disabled**
- No remote or LAN endpoint support
- Per-turn operator attestation required
- A bounded 60-second default turn timeout (10–120 seconds)

To enable the bridge after installing and reviewing OpenMinion:

```sh
export GENESIS_OPENMINION_URL="http://127.0.0.1:18789"
export GENESIS_OPENMINION_ALLOW_TURNS=true
node genesis-server.cjs
```

The Genesis checkbox is an additional operator confirmation, not a substitute for OpenMinion's own permission policy. Configure OpenMinion itself with read-only tools by default, no unsandboxed host command execution, and approval-required writes. Inspect its effective runtime posture before enabling turns. Keep both services loopback-only.

## Memory and learning

- `genesis-data/pltms.json` is the canonical server-backed PLTMS 1.0 vault. Genesis verifies every SHA-256 record and previous-hash link before accepting an update.
- Browser local storage is only an offline viewing cache for PLTMS. The episodic event notebook remains a separate, bounded browser-local telemetry cache.
- `genesis-data/learning.json` stores operator-entered objectives, predictions, observed outcomes, feedback and 1–5 scores. It is an evaluation dataset, not automatic model training.
- Checkpoints include the core memory, approvals, PLTMS and learning observations. Restore remains a separate operator-reviewed feature and is not automatic.

Do not store passwords, API keys, recovery codes, private keys, or other secrets in Genesis memory.

## API

- `GET /api/health` — Genesis health and safety boundary.
- `GET /api/continuity/status` — resource telemetry and core/PLTMS integrity.
- `GET /api/continuity/checkpoints`, `POST /api/continuity/checkpoint` — checkpoint inventory and creation.
- `GET /api/pltms`, `POST /api/pltms` — canonical PLTMS read/write with chain validation.
- `GET /api/learning`, `POST /api/learning` — prediction/outcome/feedback records.
- `GET /api/openminion/status` — inspect OpenMinion health, posture and tool-exposure endpoints.
- `POST /api/openminion/turn` — submit one bounded turn when explicitly enabled and attested.
- `POST /api/council/run` — deterministic local council draft; no tools are executed.
- `GET/POST /api/memory`, `GET /api/memory/verify` — original Genesis event memory chain.
- `GET /api/approvals`, `POST /api/approvals/:id` — record manual approval decisions; this does not execute work.

## Tests

```sh
node --check genesis-server.cjs
node --check security-lab.cjs
node smoke-test.cjs
node genesis3-test.cjs
node genesis4-test.cjs
node genesis5-test.cjs
node genesis6-test.cjs
```

Genesis 6 tests use a local mock OpenMinion server. They verify the bridge, default-off behavior, explicit attestation, memory chain validation, tamper rejection, learning records, and checkpoint coverage. They do not prove the real OpenMinion runtime or a real model provider works on your phone.

## Boundaries and limitations

- OpenMinion is a separately installed public-preview runtime. Genesis does not control its internal permissions. A configured OpenMinion instance may have tools and capabilities beyond the Genesis UI; configure and inspect it independently.
- `forced_tools: []` is sent as an empty forced-tool list; it is not claimed as a complete security sandbox or guarantee that no tool can execute.
- No automatic self-modification, hidden replication, shutdown evasion, or autonomous recovery is implemented.
- The learning ledger records evidence for future evaluation; it does not train a model or rewrite code.
- Genesis memory is plaintext. SHA-256 chaining detects accidental/partial changes but is not encryption or protection against an attacker who can rewrite the entire data directory.
- The local APIs have no authentication. Keep them loopback-only; do not expose them to a LAN, public interface, reverse proxy or shared host without a separate security design and review.
- No consciousness, AGI or superintelligence is claimed. The Global Workspace, IIT-inspired diagnostic and optimizer are research demonstrations, not evidence of subjective experience or general intelligence.

Origin Genome attribution from the supplied project source is retained. See `ORIGIN.md`.
