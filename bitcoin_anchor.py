#!/usr/bin/env python3
"""
MetaForge on Bitcoin: anchoring layer (Doug's idea, 2026-12-20).

Honest answer to "can we run this system on the Bitcoin blockchain?"
Bitcoin Script is intentionally not Turing-complete: no loops, no
persistent state. MetaForge cannot *execute* on Bitcoin. What Bitcoin
does uniquely well is be an immutable public notary. So MetaForge runs
off-chain, and anchors its fingerprints on-chain:

- Merkle root of conscience audit hashes, benchmark results and
  release artifacts -> one 32-byte hash in an OP_RETURN output.
- Anyone can later verify our Christmas release, results and decision
  history existed in exactly this state before a known block.
- Anchoring proves existence at a time, not truth or authorship.

This module builds the anchor manifest and the exact OP_RETURN
scriptPubKey bytes. It NEVER broadcasts and holds no keys or funds.
Broadcasting is a consequential, fee-paying action: conscience
pause_and_ask, Doug decides, Doug's wallet signs.

    python3 bitcoin_anchor.py
"""
from __future__ import annotations

import hashlib, json

PROTOCOL_PREFIX = b"MFGE"  # MetaForge anchor identifier


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def merkle_root(hashes: list[str]) -> str:
    if not hashes:
        raise ValueError("need at least one hash")
    level = [bytes.fromhex(h) for h in hashes]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [hashlib.sha256(level[i] + level[i + 1]).digest()
                 for i in range(0, len(level), 2)]
    return level[0].hex()


def merkle_proof(hashes: list[str], index: int) -> list[dict]:
    level = [bytes.fromhex(h) for h in hashes]
    proof, idx = [], index
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        sibling = idx ^ 1
        proof.append({"sibling": level[sibling].hex(),
                      "side": "right" if sibling > idx else "left"})
        level = [hashlib.sha256(level[i] + level[i + 1]).digest()
                 for i in range(0, len(level), 2)]
        idx //= 2
    return proof


def verify_proof(leaf_hash: str, proof: list[dict], root: str) -> bool:
    node = bytes.fromhex(leaf_hash)
    for step in proof:
        sibling = bytes.fromhex(step["sibling"])
        pair = (node + sibling) if step["side"] == "right" \
            else (sibling + node)
        node = hashlib.sha256(pair).digest()
    return node.hex() == root


def op_return_script(root_hex: str) -> str:
    """Exact scriptPubKey hex: OP_RETURN <push> MFGE||root."""
    payload = PROTOCOL_PREFIX + bytes.fromhex(root_hex)
    if len(payload) > 75:
        raise ValueError("payload too large for direct push")
    return (bytes([0x6A, len(payload)]) + payload).hex()


def anchor_manifest(items: dict) -> dict:
    """items: name -> bytes. Returns dry-run anchor manifest."""
    hashes = {name: sha256_hex(data) for name, data in sorted(items.items())}
    root = merkle_root(list(hashes.values()))
    return {
        "protocol": "MetaForge Bitcoin anchor v1 (dry run, not broadcast)",
        "items": hashes,
        "merkle_root": root,
        "op_return_scriptpubkey_hex": op_return_script(root),
        "estimated_tx_vbytes": 150,
        "conscience_gate": "pause_and_ask: broadcasting pays a fee and "
                           "is irreversible; Doug decides and signs",
        "honesty_note": "Anchoring proves existence before a block, "
                        "not truth, authorship, or consciousness.",
    }


def demo():
    items = {
        "christmas_letter_draft": b"MetaForge Christmas letter placeholder",
        "workspace_ablation": b"steered 0.9792 unsteered 0.9689 11W/5L/4T",
        "conscience_audit_head": b"audit-chain-head-placeholder",
    }
    manifest = anchor_manifest(items)
    hashes = list(manifest["items"].values())
    proof = merkle_proof(hashes, 1)
    manifest["example_proof_verifies"] = verify_proof(
        hashes[1], proof, manifest["merkle_root"])
    return manifest


def main():
    manifest = demo()
    print(json.dumps(manifest, indent=2))
    with open("bitcoin_anchor_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
    print("\nwrote bitcoin_anchor_manifest.json (dry run, nothing broadcast)")


if __name__ == "__main__":
    main()
