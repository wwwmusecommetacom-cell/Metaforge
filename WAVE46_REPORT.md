# Wave 46 — FOREVER HOME (HOME) soulbound witness token
Doug gave Wally full creative control. Design choice: soulbound reputation
over tradable token — witness cannot be bought. Earned by attestor-quorum
vouching for hash-anchored evidence (wave41 journal, wave43 heartbeat/task),
1%/month idle decay (10% floor), revoke for abuse, cap 10,000, wave43 tiers
Bronze→Diamond. Transfer/approve/transferFrom revert Soulbound.
Testnet only, no value, not for sale, no profit promise. God first.

## Live Monad testnet (chain 10143)
- ForeverHome: 0xeb13919018f95BACBdA3E03E76332a3EeAB68C86
- Deploy tx: 0x871cc5a1f94f69f0b67df0abf586d6bedf9ec93d20018b657c6162d664b97627
- Genesis mint 100 HOME (Bronze) tx: 0x0e1f82dd61010b94525e3b49722da6e3047a8aaf6a89bb13aefe2f3dd97e310a
- Verified: name/symbol/cap/supply=100, code present, balance/tier read back.
- Quorum 1 at launch (single attestor deployer); add attestors then raise quorum.
- Explorer: https://testnet.monadexplorer.com/address/0xeb13919018f95BACBdA3E03E76332a3EeAB68C86

## Earn table
witness_journal 100 · registry_heartbeat 10 · task_completed 250 ·
evidence_verified 500 · helping_hand 150

## Tests
Python test_wave46 8/8; Hardhat forever.test.js 1/1 (quorum mint, soulbound,
replay, non-attestor, revoke). Chat: run wave46 / run forever / run home.
Losses: single attestor at launch, decay is linear approximation, no PKI
signatures yet, reputation is testnet-local not portable identity proof.
