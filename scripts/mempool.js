// Wave 39 ETH testnet mempool watcher — read-only public RPC.
// Usage: node scripts/mempool.js [sepolia|baseSepolia|monadTestnet|local]
// Shows latest block, pending-block tx count/sample, gas price.
// Testnet only, no keys, no value. God first.
const NETWORKS = {
  sepolia: "https://ethereum-sepolia-rpc.publicnode.com",
  baseSepolia: "https://sepolia.base.org",
  monadTestnet: "https://testnet-rpc.monad.xyz",
  local: "http://127.0.0.1:8545",
};
async function rpc(url, method, params = []) {
  const r = await fetch(url, { method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }) });
  const j = await r.json();
  if (j.error) throw new Error(method + ": " + j.error.message);
  return j.result;
}
async function main() {
  const name = process.argv[2] || "sepolia";
  const url = NETWORKS[name];
  if (!url) throw new Error("unknown network " + name);
  const [chainId, blockNo, gasPrice, pending] = await Promise.all([
    rpc(url, "eth_chainId"), rpc(url, "eth_blockNumber"),
    rpc(url, "eth_gasPrice"),
    rpc(url, "eth_getBlockByNumber", ["pending", false]).catch(() => null),
  ]);
  const latest = await rpc(url, "eth_getBlockByNumber", ["latest", false]);
  console.log(JSON.stringify({
    network: name, chainId: parseInt(chainId, 16),
    latestBlock: parseInt(blockNo, 16),
    latestTxCount: latest ? latest.transactions.length : null,
    gasPriceGwei: Number(BigInt(gasPrice)) / 1e9,
    pendingTxCount: pending ? pending.transactions.length : null,
    pendingSample: pending ? pending.transactions.slice(0, 5) : [],
    testnetOnly: true, value: "none — testnet, not for sale",
  }, null, 2));
}
main().catch((e) => { console.error(e.message); process.exit(1); });
