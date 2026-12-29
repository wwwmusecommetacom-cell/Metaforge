# Genesis 5.0 Continuity Engine

## Purpose

Preserve data integrity and recoverability—not an independent survival objective. The operator retains control over shutdown, deletion, backups, network access and software updates.

## Implemented

- SHA-256 verification of the existing append-only memory chain.
- Operator-triggered snapshots of memory and approval records.
- SHA-256 integrity digest for each snapshot.
- Checkpoint inventory and integrity status endpoint.
- Process and host memory telemetry, uptime and available disk telemetry where Node supports `statfsSync`.
- Refuse checkpoint creation if the memory chain fails verification.
- Loopback-only service; no outbound network calls, hidden replication, process respawn, anti-shutdown logic or autonomous code changes.

## API

- `GET /api/continuity/status`
- `GET /api/continuity/checkpoints`
- `POST /api/continuity/checkpoint`

Checkpoint creation is a user/operator action. This release inventories and verifies snapshots; it does not automatically restore them. Recovery should be a separate reviewed operation with explicit target selection, pre-restore backup and a dry-run integrity check.

## Threat model and limitations

The hash digest detects accidental or partial tampering, but an attacker with write access to the data directory can rewrite both the snapshot and its digest. Use independent/off-device backups and OS-level permissions. Memory and approvals remain plaintext JSON. The local API has no authentication; keep it bound to loopback and do not expose it to a LAN or public network.

No mechanism should resist an authorized shutdown, conceal itself, evade monitoring, replicate without consent, or disable operator controls.
