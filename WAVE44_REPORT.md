# Wave 44 — MFTC testnet bridge + testnet gas exchange

Doug approved Dec 26, 2026. Testnet only, no value, not for sale,
no mainnet, no fees/profit. God first. Mental privacy.

## Built
- `contracts/MetaforgeBridge.sol` — `MetaforgeBridgeLock` (lock MFTC,
  emit nonce/recipient/amount/destChain; unlock on burn proof) and
  `WrappedMFTC` (mint only with validator-attestation quorum, burn
  emits proof). Replay protection (sourceChain, nonce), pause, Doug
  owner gate, constructor refuses non-testnet chains
  (10143/80002/84532/11155111/31337 local only).
- `contracts/GasExchange.sol` — inventory vault per chain, deposit
  surplus testnet gas, relayer pays dest gas from inventory with
  attestation + replay protection, per-address daily cap 0.1,
  max payout 0.05, low-water alert 0.02, pause. **Honest: exchange
  redistributes faucet-seeded inventory; it does not create gas.**
- `scripts/deploy-bridge.js` — refuses mainnet, deploys lock on
  Monad / WrappedMFTC on dest + gas vault everywhere, writes
  `deployments/bridge-<network>.json`.
- `scripts/bridge-relayer.js` — dry-run default; `--execute` relays
  Locked→mint and Burned→unlock with validator signatures from env.
- `wave44_bridge.py` + chat `run wave44` / `run bridge status` /
  `run gas`. Hardhat config adds Polygon Amoy 80002.
- Existing route documented: Superbridge (superbridge.app)
  Sepolia → Base Sepolia already moves testnet ETH that leg; the
  vault covers Monad/Amoy legs it does not.

## Deployed (Monad testnet 10143, verified eth_getCode)
- BridgeLock: `0x66cc312d18cc7458762bb7e11d6117890f6c08e5` (7698 bytes)
  tx 0x8a2b7cc1328d13bc72e9fdebc0d88a9720d878b1867775ec95101a3f12b1c40b
- GasExchange: `0x1aa5a959a9e5d92384dcbbaabb2c25cc451c4731` (8874 bytes)
  tx 0x5481f96ce33c4125f0f9f0406d926caf2c6f3dc391bb81f1b0eb4db3eccf7e50
- MFTC: `0x4ca78526a702fbcad996ae8905e9fb672ce57b5c`; owner/validator
  deployer `0xF7E81DA77fb51379f16c043C1AF00916F5CD2aFa`, quorum 1
  initially (Doug-controlled; raise with more validators).
- Dest chains 80002/84532/11155111 allowlisted on both contracts.
- Hardhat RPC hit VM proxy "other side closed"; deployed via signed
  raw tx + curl RPC (wave 39 pattern). All 8 txs status 0x1.

## Faucet blockers (deployer balance proven 0 via public RPC)
- Polygon Amoy: claim POL https://faucet.polygon.technology
- Base Sepolia: claim ETH https://www.coinbase.com/faucets/base-ethereum-sepolia-faucet
- Sepolia: claim ETH https://cloud.google.com/application/web3/faucet/ethereum/sepolia
Then `hardhat run scripts/deploy-bridge.js --network <net>` per chain
deploys WrappedMFTC + gas vault; seed vaults from faucets to enable
gas payouts. No captcha bypass attempted.

## Tests
- Hardhat 15 passing (3 wave39 + 7 bridge + 5 gas): lock, mint
  quorum, replay, wrong chain, duplicate signer, burn→unlock round
  trip, pause, caps, insufficient inventory, low-water.
- Python test_wave44 7 OK; root + full suite in PR report.
- Benchmark: round trip conserved, replay blocked, gas cap sequence
  paid/paid/daily_cap.

## Honest losses
- Dest chains undeployed until Doug claims faucets.
- Validator quorum initially 1 Doug-controlled key, not decentralized.
- Gas exchange 1:1 testnet units, no price oracle (testnet only).
- Relayer single-operator, dry-run default; inventory starts empty.

## Bitcoin testnet4 leg (BIP94)
- Params verified: magic 0x1c163f28, P2P 48333, RPC 48332, tb1
  addresses, genesis 00000000da84f2ba...f043, explorer
  mempool.space/testnet4. Faucets: bitcoinfaucet.uo1.net,
  faucet.terrawallet.us/bitcoin-testnet4, eternitybits.com/faucet.
- `contracts/BitcoinHTLC.sol`: MetaforgeHTLC (SHA-256 hashlock,
  timelock claim/refund, pairs with testnet4 txid) + WrappedTBTC
  (8-dec sats, mint needs quorum attestation of txid at >=3
  confirmations, txid replay-protected, burn = release request).
  BTC-side P2WSH HTLC script documented in contract header.
- Deployed Monad testnet: HTLC 0xa389a41c025ab1d61187ea9a0579762a8545d4bc,
  WrappedTBTC 0xe9c0750d1ae13afb91b13b1b2600cc54d1a17632.
- tb1 bech32/bech32m validation in Python (bc1 mainnet rejected).
- No mainnet BTC, no real funds, keys never in repo. Relayer verifies
  lock txid + confirmations via explorer/own node before attesting.

## Bitcoin regtest leg (local play chain)
- `regtest/bitcoin-regtest.conf` + `regtest/regtest.sh`: local
  bitcoind regtest, mine 101 blocks to faucet wallet (coinbase
  matures at 100). bitcoind NOT installed on this VM — script exits
  honestly; logic simulated in Python (mine/maturity/credit/caps).
- bcrt1 address validation. Exchange accepts regtest deposits only
  as internal play credit toward testnet gas payout, capped by daily
  cap AND real faucet-seeded inventory. **Regtest BTC is
  unlimited/worthless and creates NO external gas.**
