# MetaForge and Bitcoin — design (Doug's idea, 2026-12-20)

## The honest answer

MetaForge cannot *run* on the Bitcoin blockchain. Bitcoin Script is
intentionally not Turing-complete: no loops, no persistent state,
every script terminates in bounded time. That limitation is Bitcoin's
security design, not a bug. Evolution, workspaces and conscience need
real computation, which happens off-chain.

What Bitcoin does uniquely well is be an immutable, permissionless
public notary. So the design is: **compute off-chain, anchor on-chain.**

## Layer 1 — Anchoring (built: `bitcoin_anchor.py`)

- Collect hashes of what matters: conscience audit-chain head,
  benchmark/ablation results, release artifacts, Christmas letter.
- Build a Merkle tree; anchor only the 32-byte root in one OP_RETURN
  output with our `MFGE` protocol prefix. One small transaction
  timestamps unlimited documents.
- Anyone can verify with a Merkle proof that our results and decision
  history existed in exactly this state before a known block.
- Anchoring proves existence at a time — not truth, not authorship,
  not consciousness. We say so in the manifest itself.
- Dry run only in code. Broadcasting pays a fee and is irreversible:
  conscience verdict pause_and_ask, Doug decides, Doug's wallet signs.
  MetaForge never holds keys or funds.

## Layer 2 — Provenance for the Christmas release

Anchor the release commit hash and letter on Dec 25, so the gift's
origin — Doug, Muse, Copilot, Supernova, Wally, DeepSeek — is
provable forever, whatever anyone later claims.

## Layer 3 — Future possibilities (research, not promises)

- Lightning micropayments for compute or collaborator tips.
- Multisig treasury if the project ever holds funds (human keys only).
- Sidechains/rollups if on-chain state ever becomes necessary.
- OpenTimestamps calendars as a free anchoring alternative.

## What we will never do

- Hold or move anyone's bitcoin without explicit human authorization.
- Claim anchoring proves anything beyond existence-at-a-time.
- Put private data on-chain; only hashes ever touch the chain.
  Mental privacy applies to blockchains too.
