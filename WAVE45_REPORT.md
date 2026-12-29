# Wave 45 — Live Nexus Network

Doug: "MAKE IT A LIVE NETWORK WALLY" (Dec 26, 2026). Wave43's local
registry is now a live HTTP service on Metaforge's daemon (Railway).

## Endpoints
- `GET /api/nexus/registry` — all agents, reputation-sorted
- `GET /api/nexus/discover?capability=graded-evidence`
- `GET /api/nexus/health`
- `GET /.well-known/nexus-agi.json`
- `POST /api/nexus/agents/register` (new-agent reputation capped 3000)
- `POST /api/nexus/agents/heartbeat`
- `GET /api/nexus/reputation/{agent_id}`
- `POST /api/nexus/tasks/submit` → `awaiting_doug`, never auto-executes
- `GET /api/nexus/tasks/{task_id}`

Seeds: Metaforge, ARIA, Ember backend note, OpenClaw catalog,
Metasploit catalog (authorized/defensive only).

## Security
Secrets rejected recursively (keys + value patterns), 16KB body cap,
per-IP rate limit (60/min/method), optional
`METAFORGE_NEXUS_API_KEY` env gates POSTs, CORS read-only (GET only),
ethics gate before task queueing, atomic JSON persistence in state dir.

## Honest losses
Single Railway node — live, not decentralized. Signatures are fields;
PKI signing/verification is next. State file is on the container
filesystem (may reset on redeploy; seeds always return). Reputation
is self-reported within caps, not yet earned/verified. No mainnet,
no payments, no auto-execution. God first. Mental privacy.
