// Wave 47 addition: deploy WrappedTBTC to Amoy/Base Sepolia/Sepolia.
// TESTNET ONLY, refuses mainnet. Run after Doug claims faucet gas:
//   Amoy:        https://faucet.polygon.technology
//   Base Sepolia:https://www.coinbase.com/faucets/base-ethereum-sepolia-faucet
//   Sepolia:     https://cloud.google.com/application/web3/faucet/ethereum/sepolia
// Usage: PRIVATE_KEY=... npx hardhat run scripts/deploy-wtbtc-testnets.js --network polygonAmoy
// (key via env only, never logged/committed). Balances were 0 on 2026-12-26.
const fs = require("fs"), path = require("path"), hre = require("hardhat");
const TESTNETS = { 10143: "monadTestnet", 80002: "polygonAmoy",
  84532: "baseSepolia", 11155111: "sepolia", 31337: "hardhat" };
async function main() {
  const net = await hre.ethers.provider.getNetwork();
  const chainId = Number(net.chainId);
  if (!(chainId in TESTNETS)) throw new Error(`REFUSING non-testnet chain ${chainId}`);
  const [deployer] = await hre.ethers.getSigners();
  if (!deployer) throw new Error("No PRIVATE_KEY signer");
  const bal = await hre.ethers.provider.getBalance(deployer.address);
  console.log(`network=${TESTNETS[chainId]} deployer=${deployer.address} balance=${hre.ethers.formatEther(bal)}`);
  if (bal === 0n) throw new Error("Balance 0 — claim faucet first (see header)");
  const owner = process.env.OWNER || deployer.address;
  const validators = (process.env.VALIDATORS || deployer.address)
    .split(",").map(s => s.trim()).filter(Boolean);
  const quorum = Number(process.env.QUORUM || 1);
  const c = await (await hre.ethers.getContractFactory("WrappedTBTC"))
    .deploy(owner, validators, quorum, 3);
  await c.waitForDeployment();
  const record = { wave: 47, kind: "WrappedTBTC", network: TESTNETS[chainId],
    chainId, address: await c.getAddress(), owner, validators, quorum,
    requiredConfirmations: 3, testnetOnly: true,
    honest: "wtBTC testnet play, no value, not Doug's Base $TBTC, no mainnet",
    deployedAt: new Date().toISOString() };
  const dir = path.join(__dirname, "..", "deployments");
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, `wtbtc-${TESTNETS[chainId]}.json`),
    JSON.stringify(record, null, 2));
  console.log(JSON.stringify(record, null, 2));
}
main().catch(e => { console.error(e.message); process.exit(1); });
