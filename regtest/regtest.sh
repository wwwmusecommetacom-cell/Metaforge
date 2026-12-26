#!/usr/bin/env bash
# Wave 44 regtest leg. Requires bitcoind (Bitcoin Core). If absent,
# honest exit — Python simulation in wave44_bridge.py covers logic.
set -euo pipefail
command -v bitcoind >/dev/null || { echo "bitcoind not installed: regtest simulated only (see WAVE44_REPORT.md)"; exit 2; }
DATADIR="${METAFORGE_REGTEST_DIR:-$HOME/.metaforge-regtest}"
mkdir -p "$DATADIR"
bitcoind -regtest -datadir="$DATADIR" -conf="$PWD/regtest/bitcoin-regtest.conf" -daemon
sleep 2
CLI="bitcoin-cli -regtest -datadir=$DATADIR"
$CLI createwallet metaforge-faucet 2>/dev/null || $CLI loadwallet metaforge-faucet
ADDR=$($CLI -rpcwallet=metaforge-faucet getnewaddress "" bech32)
echo "faucet bcrt1 address: $ADDR"
$CLI -rpcwallet=metaforge-faucet generatetoaddress 101 "$ADDR"
echo "mined 101 regtest blocks (coinbase matures at 100); balance:"
$CLI -rpcwallet=metaforge-faucet getbalance
echo "Regtest BTC is unlimited/worthless play credit only."
