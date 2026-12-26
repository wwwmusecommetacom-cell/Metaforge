// Wave 44 bridge relayer — TESTNET ONLY, dry-run by default.
// Watches Locked (Monad) -> collects validator attestations -> mint
// WrappedMFTC on dest; watches Burned (dest) -> unlock on Monad.
// Validators sign the attestation digest with keys from env
// VALIDATOR_KEYS (comma-separated, never logged). Initially Doug-
// controlled quorum; honest limit: not a decentralized validator set.
// Usage: node scripts/bridge-relayer.js [--execute]  (default dry-run)
const { ethers } = require("ethers");

const CHAINS = {
  10143: { name: "Monad testnet", rpc: process.env.MONAD_TESTNET_RPC_URL || "https://testnet-rpc.monad.xyz" },
  80002: { name: "Polygon Amoy", rpc: process.env.POLYGON_AMOY_RPC_URL || "https://rpc-amoy.polygon.technology" },
  84532: { name: "Base Sepolia", rpc: process.env.BASE_SEPOLIA_RPC_URL || "https://sepolia.base.org" },
  11155111: { name: "Sepolia", rpc: process.env.SEPOLIA_RPC_URL || "https://ethereum-sepolia-rpc.publicnode.com" },
};
const MINT = ethers.keccak256(ethers.toUtf8Bytes("METAFORGE_BRIDGE_MINT_V1"));
const UNLOCK = ethers.keccak256(ethers.toUtf8Bytes("METAFORGE_BRIDGE_UNLOCK_V1"));
const LOCK_ABI = ["event Locked(address indexed sender,address indexed recipient,uint256 amount,uint256 indexed destChain,uint256 nonce)",
  "function unlock(address,uint256,uint256,uint256,bytes[])",
  "function processed(uint256,uint256) view returns (bool)"];
const WRAPPED_ABI = ["event Burned(address indexed sender,address indexed recipient,uint256 amount,uint256 indexed destChain,uint256 nonce)",
  "function mintWithAttestation(address,uint256,uint256,uint256,bytes[])",
  "function processed(uint256,uint256) view returns (bool)"];

function assertTestnet(chainId) {
  if (!(chainId in CHAINS)) throw new Error(`REFUSING non-testnet chain ${chainId}`);
}
async function attest(domain, src, dst, nonce, recipient, amount, wallets) {
  const inner = ethers.keccak256(ethers.AbiCoder.defaultAbiCoder().encode(
    ["bytes32","uint256","uint256","uint256","address","uint256"],
    [domain, src, dst, nonce, recipient, amount]));
  const sigs = [];
  for (const w of wallets) sigs.push(await w.signMessage(ethers.getBytes(inner)));
  return sigs;
}

async function main() {
  const execute = process.argv.includes("--execute");
  const lockAddr = process.env.BRIDGE_LOCK_ADDRESS;
  const wrapped = JSON.parse(process.env.WRAPPED_ADDRESSES || "{}"); // {"80002":"0x.."}
  if (!lockAddr) { console.log("BRIDGE_LOCK_ADDRESS not set — deploy lock first. Dry config:", Object.keys(CHAINS)); return; }
  const keys = (process.env.VALIDATOR_KEYS || "").split(",").filter(Boolean);
  const relayerKey = process.env.PRIVATE_KEY;
  console.log(`relayer mode=${execute ? "EXECUTE" : "DRY-RUN"} validators=${keys.length} dests=${Object.keys(wrapped)}`);
  const srcProvider = new ethers.JsonRpcProvider(CHAINS[10143].rpc);
  const lock = new ethers.Contract(lockAddr, LOCK_ABI, srcProvider);
  lock.on("Locked", async (sender, recipient, amount, destChain, nonce) => {
    const dst = Number(destChain); assertTestnet(dst);
    console.log(`Locked nonce=${nonce} amount=${amount} -> chain ${dst} recipient=${recipient}`);
    if (!execute || !wrapped[dst] || !relayerKey) { console.log("  dry-run / missing dest config, not minting"); return; }
    const provider = new ethers.JsonRpcProvider(CHAINS[dst].rpc);
    const signer = new ethers.Wallet(relayerKey, provider);
    const w = new ethers.Contract(wrapped[dst], WRAPPED_ABI, signer);
    if (await w.processed(10143, nonce)) { console.log("  already processed, skip"); return; }
    const wallets = keys.map(k => new ethers.Wallet(k));
    const sigs = await attest(MINT, 10143, dst, nonce, recipient, amount, wallets);
    const tx = await w.mintWithAttestation(recipient, amount, 10143, nonce, sigs);
    console.log(`  mint tx ${tx.hash}`); await tx.wait();
  });
  for (const [dstStr, addr] of Object.entries(wrapped)) {
    const dst = Number(dstStr); assertTestnet(dst);
    const provider = new ethers.JsonRpcProvider(CHAINS[dst].rpc);
    const w = new ethers.Contract(addr, WRAPPED_ABI, provider);
    w.on("Burned", async (sender, recipient, amount, destChain, nonce) => {
      console.log(`Burned chain=${dst} nonce=${nonce} amount=${amount} -> Monad recipient=${recipient}`);
      if (!execute || !relayerKey) { console.log("  dry-run, not unlocking"); return; }
      const signer = new ethers.Wallet(relayerKey, srcProvider);
      const l = new ethers.Contract(lockAddr, LOCK_ABI, signer);
      if (await l.processed(dst, nonce)) { console.log("  already processed, skip"); return; }
      const wallets = keys.map(k => new ethers.Wallet(k));
      const sigs = await attest(UNLOCK, dst, 10143, nonce, recipient, amount, wallets);
      const tx = await l.unlock(recipient, amount, dst, nonce, sigs);
      console.log(`  unlock tx ${tx.hash}`); await tx.wait();
    });
  }
  console.log("relayer listening (Ctrl-C to stop)");
}
if (require.main === module) main().catch(e => { console.error(e.message); process.exit(1); });
module.exports = { CHAINS, assertTestnet, attest, MINT, UNLOCK };
