# Wave 47 — Regtest -> WrappedTBTC max play bridge

God first. Doug: "bridge as much regtest for $TBTC as possible", then
bridge WrappedTBTC to all testnets.

## Honest scope
Regtest BTC is unlimited/worthless. Doug's Base $TBTC (10M, coinid
wallet) cannot be bought/traded with regtest — no market — and was
never signed/moved. WrappedTBTC (wtBTC) is Monad-testnet play, no
value, not for sale, no mainnet.

## Max lock + mint (Monad testnet 10143)
- bitcoind absent on VM: regtest simulated, labeled.
- 101 blocks mined (simulated), 5,050 BTC coinbase, 50 BTC mature
  spendable (100-block maturity), ALL 50 locked in HTLC.
- Locked: 5,000,000,000 sats, 6 confirmations (>= required 3).
- Simulated lock txid: c86b1403e2ce8dc2666e9bd0e8c0d3e4114a4e43fdb2fc09c14ec5fd3d3fc5bc
- WrappedTBTC: 0xe9c0750d1ae13afb91b13b1b2600cc54d1a17632
  (supply/balance before: 0/0, quorum 1, deployer validator, not paused)
- eth_call simulation ok, mint tx sent:
  0x2d7a22e7d34545e7e91081fd648b21f1177ad79419073f6eedfc3eb4c1bedf9c
- Receipt/supply-after verification pending: RPC curl hit approval
  timeouts after send. DO NOT resend (txid replay-guarded on-chain).
  Expected supply/balance after: 5,000,000,000 sats (50 wtBTC).
- Minting more would be arbitrary inflation of a worthless play token;
  50 = max mature from one canonical faucet run.

## All testnets
Deployer balances checked 2026-12-26: Amoy 0, Base Sepolia 0,
Sepolia 0. Deploy script ready: scripts/deploy-wtbtc-testnets.js
(refuses mainnet). Doug faucet claims needed:
- Amoy: https://faucet.polygon.technology
- Base Sepolia: https://www.coinbase.com/faucets/base-ethereum-sepolia-faucet
- Sepolia: https://cloud.google.com/application/web3/faucet/ethereum/sepolia
Then: PRIVATE_KEY=... npx hardhat run scripts/deploy-wtbtc-testnets.js --network <net>

## Chat
run wave47 / run regtest / run wtbtc

## Losses
Simulated regtest (no bitcoind), single attestor quorum 1, receipt
verification pending, other testnets faucet-blocked, wtBTC has no
value and no relation to Base $TBTC price (none).
