// Wave 44 bridge deploy — TESTNET ONLY. Refuses mainnet chain ids.
// Monad testnet (10143): deploys MetaforgeBridgeLock for live MFTC.
// Dest testnets (80002/84532/11155111): deploys WrappedMFTC.
// Env: PRIVATE_KEY (deployer, never logged), VALIDATORS (comma addrs,
// default deployer), QUORUM (default 1 if single validator else 2).
// Doug is owner gate: OWNER env or deployer.
const fs = require("fs");
const path = require("path");
const hre = require("hardhat");

const TESTNETS = { 10143: "monadTestnet", 80002: "polygonAmoy", 84532: "baseSepolia", 11155111: "sepolia", 31337: "hardhat" };
const MFTC_MONAD = "0x4ca78526a702fbcad996ae8905e9fb672ce57b5c";
const CAP = hre.ethers.parseEther("1000000");

async function main() {
  const net = await hre.ethers.provider.getNetwork();
  const chainId = Number(net.chainId);
  if (!(chainId in TESTNETS)) throw new Error(`REFUSING non-testnet chain ${chainId}`);
  const [deployer] = await hre.ethers.getSigners();
  if (!deployer) throw new Error("No PRIVATE_KEY signer");
  const owner = process.env.OWNER || deployer.address;
  const validators = (process.env.VALIDATORS || deployer.address).split(",").map(s => s.trim()).filter(Boolean);
  const quorum = Number(process.env.QUORUM || (validators.length > 1 ? 2 : 1));
  const bal = await hre.ethers.provider.getBalance(deployer.address);
  console.log(`network=${TESTNETS[chainId]} chain=${chainId} deployer=${deployer.address} balance=${hre.ethers.formatEther(bal)}`);
  if (bal === 0n) throw new Error("Deployer balance 0 — claim testnet faucet first (see WAVE44_REPORT.md)");

  let contract, kind;
  if (chainId === 10143 || chainId === 31337) {
    kind = "MetaforgeBridgeLock";
    const token = process.env.MFTC_ADDRESS || MFTC_MONAD;
    contract = await (await hre.ethers.getContractFactory(kind)).deploy(owner, token, validators, quorum);
    await contract.waitForDeployment();
    for (const d of [80002, 84532, 11155111]) await (await contract.setChainAllowed(d, true)).wait();
  } else {
    kind = "WrappedMFTC";
    contract = await (await hre.ethers.getContractFactory(kind)).deploy(owner, CAP, validators, quorum);
    await contract.waitForDeployment();
    await (await contract.setChainAllowed(10143, true)).wait();
  }
  const address = await contract.getAddress();
  // Gas exchange vault on every chain (inventory seeded by faucets).
  const gas = await (await hre.ethers.getContractFactory("MetaforgeGasExchange"))
    .deploy(owner, validators, quorum, hre.ethers.parseEther("0.1"),
            hre.ethers.parseEther("0.05"), hre.ethers.parseEther("0.02"));
  await gas.waitForDeployment();
  for (const d of [10143, 80002, 84532, 11155111])
    if (d !== chainId) await (await gas.setChainAllowed(d, true)).wait();
  const gasAddress = await gas.getAddress();
  const record = { wave: 44, kind, network: TESTNETS[chainId], chainId, address, owner,
    validators, quorum, gasExchange: gasAddress, testnetOnly: true, deployedAt: new Date().toISOString() };
  const dir = path.join(__dirname, "..", "deployments");
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, `bridge-${TESTNETS[chainId]}.json`), JSON.stringify(record, null, 2));
  console.log(JSON.stringify(record, null, 2));
}
main().catch(e => { console.error(e.message); process.exit(1); });
