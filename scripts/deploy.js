// Wave 39 deploy — TESTNET ONLY. Refuses mainnet chainIds.
// PRIVATE_KEY from env only (hardhat.config.js); never logged.
// Owner defaults to deployer; set OWNER_ADDRESS to Doug's address.
const hre = require("hardhat");

async function main() {
  const { chainId } = await hre.ethers.provider.getNetwork();
  if (![11155111n, 84532n, 10143n, 31337n].includes(chainId)) {
    throw new Error(`Refusing non-testnet chainId ${chainId}`);
  }
  const [deployer] = await hre.ethers.getSigners();
  const owner = process.env.OWNER_ADDRESS || deployer.address;
  const cap = hre.ethers.parseUnits(process.env.TOKEN_CAP || "1000000", 18);
  console.log("network chainId:", chainId.toString());
  console.log("deployer:", deployer.address);
  console.log("token owner:", owner);

  const Token = await hre.ethers.getContractFactory("MetaforgeToken");
  const token = await Token.deploy(owner, cap);
  await token.waitForDeployment();
  console.log("MetaforgeToken:", await token.getAddress());

  const arbiter = process.env.ARBITER_ADDRESS || deployer.address;
  const beneficiary = process.env.BENEFICIARY_ADDRESS || owner;
  const Escrow = await hre.ethers.getContractFactory("MetaforgeEscrow");
  const escrow = await Escrow.deploy(arbiter, beneficiary, { value: 0 });
  await escrow.waitForDeployment();
  console.log("MetaforgeEscrow:", await escrow.getAddress());
  console.log("TESTNET ONLY — no value, not for sale. God first.");
}

main().catch((e) => { console.error(e.message); process.exit(1); });
