// Wave 47: mint WrappedTBTC (wtBTC) on Monad TESTNET against simulated
// regtest HTLC lock (101 blocks, 50 BTC mature spendable, all locked).
// Regtest worthless; wtBTC testnet play; NOT Doug's Base $TBTC; no mainnet.
// Key read from DEPLOYER_KEY_FILE, never logged. RPC via curl (VM proxy).
const fs = require("fs"), path = require("path"), crypto = require("crypto");
const { execFileSync } = require("child_process");
const { ethers } = require("ethers");

const RPC = "https://testnet-rpc.monad.xyz";
const WTBTC = "0xe9c0750d1ae13afb91b13b1b2600cc54d1a17632";
const DEPLOYER = "0xF7E81DA77fb51379f16c043C1AF00916F5CD2aFa";
const SATS = 5000000000n, CONF = 6n;
const descriptor = `metaforge-wave47-regtest-htlc-lock:101:${SATS}:${DEPLOYER}`;
const TXID = "0x" + crypto.createHash("sha256").update(descriptor).digest("hex");

function rpc(method, params) {
  for (let i = 0; i < 5; i++) {
    try {
      const out = execFileSync("curl", ["-s", "-m", "30", "-X", "POST", RPC,
        "-H", "Content-Type: application/json",
        "-d", JSON.stringify({ jsonrpc: "2.0", id: 1, method, params })],
        { encoding: "utf8" });
      const j = JSON.parse(out);
      if (j.error) throw new Error(method + " " + JSON.stringify(j.error));
      return j.result;
    } catch (e) { if (i === 4) throw e; }
  }
}
const call = (data) => rpc("eth_call", [{ to: WTBTC, data }, "latest"]);
const enc = (sig, types, vals) =>
  ethers.id(sig).slice(0, 10) + ethers.AbiCoder.defaultAbiCoder()
    .encode(types, vals).slice(2);

async function main() {
  const keyFile = process.env.DEPLOYER_KEY_FILE ||
    path.join(process.env.HOME, "workspace/metaforge-testnet/DEPLOYER-PRIVATE-DO-NOT-SHARE.txt");
  const m = fs.readFileSync(keyFile, "utf8").match(/[0-9a-fA-F]{64}/);
  if (!m) throw new Error("no key found in key file");
  const wallet = new ethers.Wallet("0x" + m[0]);
  if (wallet.address !== DEPLOYER) throw new Error("key address mismatch " + wallet.address);

  const supplyBefore = BigInt(await call(enc("totalSupply()", [], [])));
  const balBefore = BigInt(await call(enc("balanceOf(address)", ["address"], [DEPLOYER])));
  const quorum = BigInt(await call(enc("quorum()", [], [])));
  const reqConf = BigInt(await call(enc("requiredConfirmations()", [], [])));
  const paused = BigInt(await call(enc("paused()", [], [])));
  const isVal = BigInt(await call(enc("isValidator(address)", ["address"], [DEPLOYER])));
  const processed = BigInt(await call(enc("txidProcessed(bytes32)", ["bytes32"], [TXID])));
  const monBal = BigInt(await rpc("eth_getBalance", [DEPLOYER, "latest"]));
  console.log(JSON.stringify({ supplyBefore: supplyBefore.toString(),
    balBefore: balBefore.toString(), quorum: quorum.toString(),
    reqConf: reqConf.toString(), paused: paused.toString(),
    isValidator: isVal.toString(), txidProcessed: processed.toString(),
    monBalance: ethers.formatEther(monBal), txid: TXID }, null, 2));
  if (paused) throw new Error("contract paused");
  if (!isVal) throw new Error("deployer not validator");
  if (CONF < reqConf) throw new Error("confirmations below required");
  if (processed) throw new Error("txid already processed (replay guard)");

  const domain = ethers.keccak256(ethers.toUtf8Bytes("METAFORGE_TBTC_MINT_V1"));
  const inner = ethers.keccak256(ethers.AbiCoder.defaultAbiCoder().encode(
    ["bytes32", "bytes32", "address", "uint256", "uint256", "uint256"],
    [domain, TXID, DEPLOYER, SATS, CONF, 10143n]));
  const sig = await wallet.signMessage(ethers.getBytes(inner));
  const data = enc("mintWithAttestation(address,uint256,bytes32,uint256,bytes[])",
    ["address", "uint256", "bytes32", "uint256", "bytes[]"],
    [DEPLOYER, SATS, TXID, CONF, [sig]]);
  // Simulate first
  await rpc("eth_call", [{ from: DEPLOYER, to: WTBTC, data }, "latest"]);
  console.log("eth_call simulation ok");

  const nonce = Number(BigInt(await rpc("eth_getTransactionCount", [DEPLOYER, "latest"])));
  const gasPrice = BigInt(await rpc("eth_gasPrice", []));
  const signed = await wallet.signTransaction({ to: WTBTC, data, nonce,
    chainId: 10143, gasLimit: 300000n, gasPrice, value: 0n, type: 0 });
  const txHash = await rpc("eth_sendRawTransaction", [signed]);
  console.log("mint tx", txHash);
  let receipt = null;
  for (let i = 0; i < 30 && !receipt; i++) {
    await new Promise(r => setTimeout(r, 3000));
    receipt = await rpc("eth_getTransactionReceipt", [txHash]);
  }
  if (!receipt) throw new Error("no receipt yet " + txHash);
  console.log("receipt status", receipt.status, "block", parseInt(receipt.blockNumber, 16));
  const supplyAfter = BigInt(await call(enc("totalSupply()", [], [])));
  const balAfter = BigInt(await call(enc("balanceOf(address)", ["address"], [DEPLOYER])));
  const record = { wave: 47, kind: "regtest->WrappedTBTC max play bridge",
    network: "monadTestnet", chainId: 10143, wrappedTBTC: WTBTC,
    recipient: DEPLOYER, regtest: { mode: "simulated (bitcoind absent on VM)",
      blocks_mined: 101, mined_btc: 5050, spendable_btc: 50, locked_btc: 50,
      locked_sats: Number(SATS), confirmations: Number(CONF),
      simulated_lock_txid: TXID.slice(2) },
    mint_tx: txHash, mint_block: parseInt(receipt.blockNumber, 16),
    receipt_status: receipt.status,
    supply_before_sats: supplyBefore.toString(),
    supply_after_sats: supplyAfter.toString(),
    balance_before_sats: balBefore.toString(),
    balance_after_sats: balAfter.toString(),
    explorer: "https://testnet.monadexplorer.com/tx/" + txHash,
    honest: "regtest worthless/unlimited; wtBTC testnet play, no value, " +
      "not Doug's Base $TBTC, not for sale, no mainnet",
    dest_testnets_pending_faucet: {
      polygonAmoy: { chainId: 80002, balance: "0",
        faucet: "https://faucet.polygon.technology", wrappedTBTC: null },
      baseSepolia: { chainId: 84532, balance: "0",
        faucet: "https://www.coinbase.com/faucets/base-ethereum-sepolia-faucet",
        wrappedTBTC: null },
      sepolia: { chainId: 11155111, balance: "0",
        faucet: "https://cloud.google.com/application/web3/faucet/ethereum/sepolia",
        wrappedTBTC: null } },
    deployedAt: new Date().toISOString() };
  const dir = path.join(__dirname, "..", "deployments");
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, "wave47-regtest-tbtc.json"),
    JSON.stringify(record, null, 2));
  console.log(JSON.stringify(record, null, 2));
}
main().catch(e => { console.error(e.message); process.exit(1); });
