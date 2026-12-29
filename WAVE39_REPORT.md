# Wave 39 — Metaforge testnet token + escrow + ETH mempool

Doug direction Dec 25 2026. **TESTNET ONLY. No mainnet, no hype,
no sale, no real funds. Token has no value.** God first.

## Built
- `contracts/MetaforgeToken.sol` — self-contained ERC-20 "Metaforge
  Testnet" (MFTC), capped supply minted once to owner at
  construction, **no mint function after launch**, burn-own only.
- `contracts/MetaforgeEscrow.sol` — arbiter pattern reimplemented
  from Alchemy escrow-hardhat (ISC): approve→beneficiary,
  refund→depositor, one-shot, state-before-transfer.
- References inspected: NomicFoundation/hardhat,
  alchemyplatform/escrow-hardhat (ISC), hardhat-token-remix (MIT),
  monad-developers/hardhat-monad (MIT). Patterns reimplemented.
- `hardhat.config.js` — Sepolia 11155111, Base Sepolia 84532,
  Monad testnet 10143 (`https://testnet-rpc.monad.xyz`, faucet
  https://faucet.monad.xyz). No mainnet network defined.
  `PRIVATE_KEY` env only, never committed/logged.
- `scripts/deploy.js` — refuses non-testnet chainIds; owner from
  `OWNER_ADDRESS` (Doug placeholder) else deployer.
- `scripts/mempool.js` + `mempool.html` — ETH testnet mempool
  explorer: pending-block tx count/sample, latest block, gas via
  public RPC. Live proof Dec 25: Sepolia block 12411195, 243
  pending txs, gas ~0.00073 gwei. (VM node needs
  `NODE_USE_ENV_PROXY=1`.)
- `wave39_testnet.py`, chat `run wave39` / `run mempool`.

## Testnet ETH / deploy state
- Fresh deployer wallet generated locally; private key stored
  outside repo, chmod 600, never shared. Public address:
  `0xF7E81DA77fb51379f16c043C1AF00916F5CD2aFa`
- Balances checked Dec 25: Sepolia 0, Base Sepolia 0, Monad
  testnet 0. Public faucets (Alchemy/QuickNode/Google) require
  account/captcha — Doug claims himself, no bypass:
  - https://www.alchemy.com/faucets/ethereum-sepolia
  - https://faucet.quicknode.com/ethereum/sepolia
  - https://cloud.google.com/application/web3/faucet/ethereum/sepolia
  - https://faucet.monad.xyz
- Ready-to-deploy one command once faucet ETH lands:
  `PRIVATE_KEY=<env> npx hardhat run scripts/deploy.js --network sepolia`
  (or `--network monadTestnet` / `baseSepolia`)
- Local Hardhat deploy proof: token + escrow deployed on chain
  31337 successfully.

## Tests
- Hardhat: 3 passing (token cap/no-mint/transfer/allowance/burn,
  escrow approve one-shot, escrow refund).
- Python wave39: 7 passing.
- Full suite: see PR/merge report. Remote CI unverified.

## Honest losses
- Not deployed to a public testnet yet — waiting on faucet ETH.
- Unaudited contracts; testnet learning machinery only.
- Testnet token/MON/ETH have no value; nothing here is for sale.
