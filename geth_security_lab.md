# Geth Security Lab — Secure vs Vulnerable JSON-RPC Exposure

**Author:** wwwmusecommetacom-cell
**Date:** 2026-12-23
**Environment:** Termux (Android arm64), Geth v1.17.12-stable
**Mode:** --dev (ephemeral local chain, no peers, no mainnet risk)

---

## 1. Purpose

This lab demonstrates — safely, on a throwaway local chain — the difference between a
correctly configured Geth node and one that exposes dangerous JSON-RPC namespaces
over HTTP. The goal is to teach:

- What "namespace exposure" means
- How to fingerprint a node's API surface
- Why --http.api and --http.vhosts matter
- How to verify a remediation

**Never run the vulnerable configuration on a node reachable from any network.**
admin + debug + --http.vhosts "*" on an internet-facing node is the exact
misconfiguration behind real-world Ethereum thefts.

---

## 2. Safety Rules

1. --dev mode only — networking disabled, no peers, chain is in-memory
2. Only 127.0.0.1 — never bind RPC to 0.0.0.0 for this lab
3. Shut down with Ctrl+C when done — the vulnerable config must not persist
4. **Never** reuse the dev private key
   0xb71c71a67e1177ad4e901695e1b4b9ee17ae16c6668d313eac2f96dbcda3f291
   on mainnet or any testnet — it is public and bot-drained instantly
5. Only test nodes you own or have explicit written permission to test

---

## 3. Prerequisites

    pkg install geth

Two Termux sessions:

| Session | Prompt | Purpose |
|---|---|---|
| Session 1 | > | Geth JavaScript console (IPC — full module access) |
| Session 2 | ~/...$ | Shell — curl calls (simulates a remote attacker) |

---

## 4. Secure Baseline

### Start the node (secure flags)

    geth --dev --http --http.api eth,web3,net

Observed log line (note vhosts=localhost):

    INFO HTTP server started  endpoint=127.0.0.1:8545  cors=  vhosts=localhost

### Attach the JS console (Session 1)

    geth attach /data/data/com.termux/files/usr/tmp/geth.ipc

Baseline checks (all in the > console):

    eth.blockNumber        // 0
    eth.accounts           // ["0x71562b71999873db5b286df957af199ec94617f7"]
    eth.getBalance(eth.accounts[0])
    // 1.15792089237316195423570985008687907853269984665640564039457584007913129639927e+77
    net.version            // "1337"
    net.peerCount          // 0  (networking disabled)
    eth.syncing            // {highestBlock: 0, ...} — nothing to sync
    admin.nodeInfo.name    // "Geth/v1.17.12-stable/android-arm64/go1.27.5"
    rpc.modules            // full list (IPC exposes everything)

Mine a block by sending a transaction:

    eth.sendTransaction({from: eth.accounts[0], to: eth.accounts[0], value: 1000})
    // "0x8f6c9e613a25d269803f90a4c677c66cc78e92cb8c06162dce5fa3323ef37e63"
    eth.blockNumber        // 1 — dev mode mines on demand when tx pending
    eth.getBlock(1).transactions
    // ["0x8f6c9e613a25d269803f90a4c677c66cc78e92cb8c06162dce5fa3323ef37e63"]

### HTTP tests from Session 2 (shell)

    # eth namespace IS exposed — should succeed
    curl -s -X POST -H "Content-Type: application/json" \
      --data '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}' \
      http://127.0.0.1:8545
    # {"jsonrpc":"2.0","id":1,"result":"0x1"}

    # admin namespace is NOT exposed — should be blocked
    curl -s -X POST -H "Content-Type: application/json" \
      --data '{"jsonrpc":"2.0","method":"admin_nodeInfo","params":[],"id":1}' \
      http://127.0.0.1:8545
    # {"jsonrpc":"2.0","id":1,"error":{"code":-32601,"message":"the method admin_nodeInfo does not exist/is not available"}}

    # Host-header spoof — should be rejected (vhost allowlist)
    curl -s -X POST -H "Content-Type: application/json" -H "Host: evil.example.com" \
      --data '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}' \
      http://127.0.0.1:8545
    # invalid host specified

    # Namespace fingerprint — should show minimal set
    curl -s -X POST -H "Content-Type: application/json" \
      --data '{"jsonrpc":"2.0","method":"rpc_modules","params":[],"id":1}' \
      http://127.0.0.1:8545
    # {"jsonrpc":"2.0","id":1,"result":{"eth":"1.0","net":"1.0","rpc":"1.0","web3":"1.0"}}

**Verdict: secure.** Only eth, net, rpc, web3 are exposed on HTTP. The rpc module is
always present (it provides rpc_modules itself) and is not a leak. admin, debug,
personal, miner, txpool, trace, dev, testing — all blocked.

---

## 5. Vulnerable Configuration (deliberate, local only)

### Stop the secure node (Ctrl+C in Session 1), then restart with bad flags

    geth --dev --http --http.api eth,web3,net,admin,debug,personal --http.vhosts "*"

Key log lines:

    ERROR Unavailable modules in HTTP API list  unavailable=[personal] available="[admin debug web3 eth txpool miner net trace dev testing]"
    INFO  HTTP server started  endpoint=127.0.0.1:8545  cors=  vhosts=*

Two things happened:

1. **personal was NOT exposed** — that namespace was removed from Geth in v1.17.
   On older Geth (v1.10–v1.13) it existed and was one of the most dangerous exposures
   (it could list unlocked accounts). Note this caveat for engagements against older nodes.
2. **vhosts=*** — the Host-header allowlist is now disabled entirely.

### Re-run the same three curls (Session 2)

    # 1) admin over HTTP — now LEAKS node info
    curl -s -X POST -H "Content-Type: application/json" \
      --data '{"jsonrpc":"2.0","method":"admin_nodeInfo","params":[],"id":1}' \
      http://127.0.0.1:8545
    # {"jsonrpc":"2.0","id":1,"result":{
    #   "id":"c78d3a379109686032e3324568b041624e7ad2baddfdadee3f561a9e264fd2db",
    #   "name":"Geth/v1.17.12-stable/android-arm64/go1.27.5",
    #   "enode":"enode://9b61f30b...@127.0.0.1:0",
    #   "ip":"127.0.0.1",
    #   "ports":{"discovery":0,"listener":0},
    #   "protocols":{"eth":{"network":1337,"genesis":"0x12bad133...",...}}
    # }}

    # 2) Host spoof — now ACCEPTED
    curl -s -X POST -H "Content-Type: application/json" -H "Host: evil.example.com" \
      --data '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}' \
      http://127.0.0.1:8545
    # {"jsonrpc":"2.0","id":1,"result":"0x0"}

    # 3) personal — still does not exist (removed from Geth 1.17)
    curl -s -X POST -H "Content-Type: application/json" \
      --data '{"jsonrpc":"2.0","method":"personal_listAccounts","params":[],"id":1}' \
      http://127.0.0.1:8545
    # {"jsonrpc":"2.0","id":1,"error":{"code":-32601,"message":"the method personal_listAccounts does not exist/is not available"}}

### What admin_nodeInfo leaked just from one call

- **Node ID** — c78d3a37... (target identifier)
- **enode URL** — enode://9b61f30b...@127.0.0.1:0 (peer discovery identity)
- **ENR record** — full discovery record
- **Chain ID + genesis hash** — 1337, 0x12bad133...
- **Client version** — Geth/v1.17.12-stable/android-arm64 → exact CVE targeting
- **Network topology** — ports, listenAddr, protocol versions

### What Host: evil.example.com being accepted means

The --http.vhosts allowlist protects against **DNS rebinding**: an attacker page makes
your browser send requests to 127.0.0.1:8545 with a spoofed Host. With vhosts=*
there is no protection — a malicious web page you visit can read your node's RPC
through your own browser.

---

## 6. Before / After — the whole finding in one table

| Command | Secure (eth,web3,net / default vhosts) | Vulnerable (admin,debug / vhosts=*) |
|---|---|---|
| eth_blockNumber | result: "0x1" | result: "0x0" (same — always works) |
| admin_nodeInfo | error: -32601 ✅ | **full node info** ❌ |
| Host: evil.example.com | invalid host specified ✅ | **accepted** ❌ |
| rpc_modules | eth, net, rpc, web3 ✅ | admin, debug, miner, trace, txpool, dev, testing ❌ |
| debug_getRawBlock | -32601 ✅ | **raw block data** ❌ |
| personal_listAccounts | -32601 (removed in v1.17) | -32601 (removed — not an exposure) |

---

## 7. Remediation

### Stop the vulnerable node

Ctrl+C in Session 1. The dev chain (in-memory) is wiped — expected.

### Restart secure

    geth --dev --http --http.api eth,web3,net

### Verify the fix (Session 2)

    # admin blocked again
    curl -s -X POST -H "Content-Type: application/json" \
      --data '{"jsonrpc":"2.0","method":"admin_nodeInfo","params":[],"id":1}' \
      http://127.0.0.1:8545
    # {"jsonrpc":"2.0","id":1,"error":{"code":-32601,"message":"the method admin_nodeInfo does not exist/is not available"}}

    # host spoof rejected again
    curl -s -X POST -H "Content-Type: application/json" -H "Host: evil.example.com" \
      --data '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}' \
      http://127.0.0.1:8545
    # invalid host specified

    # rpc_modules back to minimal
    curl -s -X POST -H "Content-Type: application/json" \
      --data '{"jsonrpc":"2.0","method":"rpc_modules","params":[],"id":1}' \
      http://127.0.0.1:8545
    # {"jsonrpc":"2.0","id":1,"result":{"eth":"1.0","net":"1.0","rpc":"1.0","web3":"1.0"}}

**All three pass → remediation verified.**

---

## 8. Hardening Checklist (for real nodes)

- [ ] --http.api limited to eth,net,web3 (add only what your app truly needs)
- [ ] **Never** expose admin, debug, personal, miner, txpool over HTTP
- [ ] --http.vhosts localhost (default) — never "*" on a reachable node
- [ ] --http.addr 127.0.0.1 — never bind 0.0.0.0 unless behind auth + TLS + firewall
- [ ] Consider WebSocket with auth instead of raw HTTP for app access
- [ ] Use IPC (geth attach) for admin tasks — local only, full module access
- [ ] Monitor: rpc_modules should return only the minimal set
- [ ] On older Geth (≤ v1.13), also confirm personal is NOT exposed

---

## 9. Quick Fingerprint — the first command on an engagement

    curl -s -X POST -H "Content-Type: application/json" \
      --data '{"jsonrpc":"2.0","method":"rpc_modules","params":[],"id":1}' \
      http://TARGET:8545

If the response contains anything beyond eth, net, rpc, web3 — flag it.
admin, debug, personal, miner over HTTP is a serious finding.

---

## 10. References

- Geth docs — JSON-RPC API: https://geth.ethereum.org/docs/interacting-with-geth/rpc
- Ethereum execution-specs forks: https://ethereum.github.io/execution-specs/src/ethereum/forks/
- CVE-2024-32972 (Geth memory-exhaustion DoS)
- Ethereum RPC fingerprinting research: ethereum-rpc-fingerprinter (PyPI)

---

*Lab performed safely on localhost in --dev mode. No real funds, no external
targets. All tools used within the scope of self-owned infrastructure.*

*Ethics reminder: only test systems you own or have explicit written permission
to test. Unauthorized access to Ethereum nodes is illegal in most jurisdictions
and funds have been stolen via exactly this misconfiguration.*
