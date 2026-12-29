"""Wave 47: regtest -> WrappedTBTC (wtBTC) max play bridge. God first.

Honest scope: regtest BTC is unlimited/worthless, mined locally
(bitcoind absent on VM -> simulated, labeled). This is NOT Doug's
Base $TBTC (coinid wallet, never signed/moved, no market exists to
trade regtest for it). WrappedTBTC on Monad testnet is testnet play,
no value, not for sale, no mainnet.

Max principled amount: one canonical 101-block regtest faucet run
matures exactly 1 coinbase = 50 BTC spendable. Lock all 50 in HTLC,
attestor (quorum 1, deployer) mints 50 wtBTC = 5,000,000,000 sats.
Minting more would be arbitrary inflation of a worthless play token.
"""
import hashlib, json, os

WRAPPED_TBTC_MONAD = "0xe9c0750d1ae13afb91b13b1b2600cc54d1a17632"
DEPLOYER = "0xF7E81DA77fb51379f16c043C1AF00916F5CD2aFa"
BLOCKS = 101
COINBASE_BTC = 50
MATURITY = 100
CONFIRMATIONS = 6  # simulated, >= contract requiredConfirmations (3)

# Destination testnets for wtBTC expansion (wave 47 addition).
# Balances checked 2026-12-26: all 0 -> faucet claim needed first.
DEST_TESTNETS = {
    "polygonAmoy": {"chainId": 80002, "rpc": "https://polygon-amoy-bor-rpc.publicnode.com",
        "faucet": "https://faucet.polygon.technology", "gas": "POL", "wrappedTBTC": None},
    "baseSepolia": {"chainId": 84532, "rpc": "https://sepolia.base.org",
        "faucet": "https://www.coinbase.com/faucets/base-ethereum-sepolia-faucet",
        "gas": "ETH", "wrappedTBTC": None},
    "sepolia": {"chainId": 11155111, "rpc": "https://ethereum-sepolia-rpc.publicnode.com",
        "faucet": "https://cloud.google.com/application/web3/faucet/ethereum/sepolia",
        "gas": "ETH", "wrappedTBTC": None},
    "monadTestnet": {"chainId": 10143, "rpc": "https://testnet-rpc.monad.xyz",
        "faucet": "https://faucet.monad.xyz", "gas": "MON",
        "wrappedTBTC": WRAPPED_TBTC_MONAD},
}

def simulate_max_lock(blocks=BLOCKS):
    mined = blocks * COINBASE_BTC
    spendable_btc = max(0, blocks - MATURITY) * COINBASE_BTC
    sats = spendable_btc * 100_000_000
    # Deterministic SIMULATED regtest lock txid (no bitcoind on VM).
    descriptor = f"metaforge-wave47-regtest-htlc-lock:{blocks}:{sats}:{DEPLOYER}"
    txid = hashlib.sha256(descriptor.encode()).hexdigest()
    secret = b"metaforge-wave47-regtest-secret"
    return {
        "mode": "simulated-regtest (bitcoind not installed on VM)",
        "blocks_mined": blocks, "mined_btc": mined,
        "spendable_btc": spendable_btc, "locked_btc": spendable_btc,
        "locked_sats": sats, "confirmations": CONFIRMATIONS,
        "simulated_lock_txid": txid,
        "htlc_hashlock_sha256": hashlib.sha256(secret).hexdigest(),
        "recipient": DEPLOYER, "wrapped_tbtc": WRAPPED_TBTC_MONAD,
        "chain_id": 10143,
        "honest": "regtest worthless/unlimited; wtBTC testnet play, no value, "
                  "not Doug's Base $TBTC, not for sale, no mainnet",
        "gates": {"auto_send": False, "auto_merge": False, "auto_deploy": False},
    }

def status():
    rec = os.path.join(os.path.dirname(__file__),
                       "deployments", "wave47-regtest-tbtc.json")
    out = simulate_max_lock()
    out["dest_testnets"] = DEST_TESTNETS
    if os.path.exists(rec):
        with open(rec) as f:
            out["record"] = json.load(f)
    return out

def run(topic=None, state_dir=None):
    s = status()
    r = s.get("record", {})
    return (f"Wave 47 regtest->wtBTC: locked {s['locked_btc']} regtest BTC "
            f"({s['locked_sats']} sats, {s['mode']}); mint tx "
            f"{r.get('mint_tx', 'pending')}; supply after "
            f"{r.get('supply_after_sats', 'pending')} sats. {s['honest']}.")

def run_all(topic=None, state_dir=None):
    s = status()
    return {"ok": True, "kind": "wave47", "reply": run(topic, state_dir),
            "locked_sats": s["locked_sats"], "record": s.get("record"),
            "auto_send": False, "auto_merge": False, "network": False}

if __name__ == "__main__":
    print(json.dumps(status(), indent=2))
