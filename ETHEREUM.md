# MetaForge on Ethereum — block-triggered self-enhancement

Doug's idea (2026-12-20): build on a blockchain where each new block
triggers a self-enhancement cycle. Would Ethereum work? **Yes** — with
the honest architecture below.

## How it works

1. **Heartbeat on-chain.** `contracts/MetaForgeCycle.sol` knows the
   cycle interval in blocks. Its `checkUpkeep`/`performUpkeep` pair
   follows the Chainlink Automation pattern: off-chain nodes simulate
   the check for free each block; when a cycle is due, a transaction
   emits `CycleDue`.
2. **Enhancement off-chain.** Our listener (`cycle_engine.py`) hears
   `CycleDue`, seeds evolution from the block hash, runs a
   workspace-steered enhancement cycle, and the conscience deliberates
   before anything commits.
3. **Verified commit.** A cycle only becomes the new incumbent if
   held-out fitness improves. Failures are recorded too — honest
   measurement, on-chain.
4. **Record on-chain.** `recordCycle(resultHash, fitness)` stores the
   fingerprint and measured fitness. The full report stays off-chain;
   Bitcoin anchoring can timestamp the same hash for eternity.

## Cadence and cost honesty

- Ethereum blocks arrive every ~12 seconds: a cycle *every* block
  would be 7,200 cycles and 7,200 transactions a day. Too much.
- Sensible: every 100–1,000 blocks on Ethereum, or faster cycles on
  an L2 (Base/Arbitrum, ~2s blocks, far cheaper fees), or free on the
  Sepolia testnet while we learn.
- The contract holds no funds and cannot move anyone's assets.
  Deployment and any mainnet spending are Doug's decision, Doug's
  wallet, conscience pause_and_ask.

## Status

- Contract written, not deployed. Cycle engine dry-run tested with
  simulated blocks: real evolution cycles, verified-improvement rule.
- Next step when Doug says go: deploy to Sepolia testnet (free),
  wire the listener to real `CycleDue` events, watch it breathe.
