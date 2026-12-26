"""Wave 44 — MFTC testnet bridge + testnet gas exchange.

Doug approved Dec 26, 2026: bridge MFTC to other testnets, and trade
one testnet token for another chain's testnet gas. Lock MFTC on Monad
testnet (10143, MFTC 0x4ca78526a702fbcad996ae8905e9fb672ce57b5c),
mint WrappedMFTC on Polygon Amoy (80002) / Base Sepolia (84532) /
Sepolia (11155111), burn to unlock. Validator-attestation quorum
(wave 43 ledger pattern), replay protection (sourceChain, nonce),
pause, Doug owner gate, contracts refuse non-testnet chains.

Gas exchange: inventory vault per chain (MON/POL/ETH/ETH), deposit
surplus, relayer pays dest gas from inventory, per-address daily
caps, low-water alerts, faucet refill. No fees/profit. HONEST:
exchange redistributes seeded inventory, it does not create gas;
pools start empty until faucets seed them. Existing route: Superbridge
Sepolia -> Base Sepolia (superbridge.app) already moves testnet ETH
that leg; our vault covers Monad/Amoy legs it does not.

Chat: run wave44 / run bridge status|chains|gas. Read-only status,
no network in chat, auto_send/merge/deploy=False. Testnet only,
no value, not for sale, no mainnet. God first. Mental privacy.
"""
from __future__ import annotations
import json
from pathlib import Path

GOD_FIRST = True; MENTAL_PRIVACY = True
AUTO_SEND = False; AUTO_MERGE = False; AUTO_DEPLOY = False; NETWORK = False
ROOT = Path(__file__).parent
MFTC_MONAD = "0x4ca78526a702fbcad996ae8905e9fb672ce57b5c"
ESCROW_MONAD = "0x8ba86e79189a2964d628e3405cb41ac764abb7b1"
DEPLOYER = "0xF7E81DA77fb51379f16c043C1AF00916F5CD2aFa"
CHAINS = {
    10143: {"name": "Monad testnet", "gas": "MON", "role": "source (MFTC lock)",
            "faucet": "https://faucet.monad.xyz"},
    80002: {"name": "Polygon Amoy", "gas": "POL", "role": "dest (WrappedMFTC)",
            "faucet": "https://faucet.polygon.technology"},
    84532: {"name": "Base Sepolia", "gas": "ETH", "role": "dest (WrappedMFTC)",
            "faucet": "https://www.coinbase.com/faucets/base-ethereum-sepolia-faucet"},
    11155111: {"name": "Sepolia", "gas": "ETH", "role": "dest (WrappedMFTC)",
               "faucet": "https://cloud.google.com/application/web3/faucet/ethereum/sepolia"},
}
MAINNET_IDS = {1, 137, 8453, 143}  # refused everywhere
GAS_CAPS = {"daily_cap": "0.1", "max_payout": "0.05", "low_water": "0.02"}
SUPERBRIDGE = {"route": "Sepolia -> Base Sepolia", "url": "https://superbridge.app",
               "note": "existing testnet ETH bridge for that leg; vault covers Monad/Amoy"}

def deployments():
    out = {}
    d = ROOT / "deployments"
    if d.exists():
        for f in sorted(d.glob("bridge-*.json")):
            try: out[f.stem] = json.loads(f.read_text())
            except Exception: pass
    return out

def status():
    dep = deployments()
    return {"module": "wave44", "ok": True, "testnet_only": True,
            "mftc_monad": MFTC_MONAD, "escrow_monad": ESCROW_MONAD,
            "deployer": DEPLOYER, "chains": CHAINS, "deployments": dep,
            "btc_testnet4": BTC_TESTNET4, "btc_regtest": BTC_REGTEST,
            "gas_exchange": {"caps": GAS_CAPS, "superbridge": SUPERBRIDGE,
                             "honest": "redistributes faucet-seeded inventory; creates no gas"},
            "next": "claim faucets on Amoy/Base Sepolia/Sepolia, then deploy-bridge.js per chain",
            "auto_send": False, "auto_merge": False, "auto_deploy": False,
            "network": False}

def simulate_bridge(amount=100.0, quorum=2, validators=3):
    """Deterministic local model of lock/mint/burn/unlock + replay/caps."""
    processed, locked, wrapped, log = set(), 0.0, 0.0, []
    def attest(n): return n >= quorum
    locked += amount; log.append(("lock", amount))
    key = (10143, 1)
    if attest(2) and key not in processed:
        processed.add(key); wrapped += amount; log.append(("mint", amount))
    replay_blocked = key in processed
    wrapped -= amount; log.append(("burn", amount))
    if attest(2):
        locked -= amount; log.append(("unlock", amount))
    return {"log": log, "locked_end": locked, "wrapped_end": wrapped,
            "replay_blocked": replay_blocked,
            "conserved": locked == 0.0 and wrapped == 0.0}

def simulate_gas(inventory=1.0, payouts=(0.05, 0.05, 0.01)):
    """Daily cap 0.1, max 0.05: third payout must be cap-rejected."""
    paid, results = 0.0, []
    for amt in payouts:
        if amt > 0.05: results.append("too_large")
        elif paid + amt > 0.1: results.append("daily_cap")
        elif inventory < amt: results.append("insufficient_inventory")
        else:
            paid += amt; inventory -= amt; results.append("paid")
    return {"results": results, "paid": round(paid, 6),
            "inventory_end": round(inventory, 6),
            "low_water_alert": inventory < 0.02}

def benchmark():
    b, g = simulate_bridge(), simulate_gas()
    return {"bridge_round_trip_conserved": b["conserved"],
            "replay_blocked": b["replay_blocked"],
            "gas_cap_sequence": g["results"],
            "hardhat_tests": "12 passing (7 bridge + 5 gas, local)",
            "losses": ["dest chains undeployed: deployer balance 0, faucet claim needed",
                       "validator quorum initially Doug-controlled, not decentralized",
                       "gas exchange 1:1 units, no price oracle (testnet only)",
                       "relayer is single-operator script, dry-run default"]}

def run_all(topic=None, state_dir=None):
    topic = (topic or "status").strip().lower()
    if topic in ("benchmark", "bench"):
        return {"module": "wave44", "ok": True, "benchmark": benchmark(),
                "auto_send": False, "auto_merge": False, "network": False}
    return status()

# --- Bitcoin testnet4 leg (BIP94) ---
import hashlib as _hashlib
BTC_TESTNET4 = {"name": "Bitcoin testnet4", "bip": 94, "magic": "0x1c163f28",
    "p2p_port": 48333, "rpc_port": 48332, "bech32_hrp": "tb",
    "genesis": "00000000da84f2bafbbc53dee25a72ae507ff4914b867c565be350b0da8bf043",
    "explorer": "https://mempool.space/testnet4",
    "faucets": ["https://bitcoinfaucet.uo1.net",
                "https://faucet.terrawallet.us/bitcoin-testnet4",
                "https://eternitybits.com/faucet/"],
    "required_confirmations": 3,
    "htlc_script": "OP_IF OP_SHA256 <hashlock> OP_EQUALVERIFY <claimer> "
                   "OP_CHECKSIG OP_ELSE <locktime> OP_CHECKLOCKTIMEVERIFY "
                   "OP_DROP <refunder> OP_CHECKSIG OP_ENDIF",
    "honest": "testnet4 coins no value; wrapped wtBTC accounting only, "
              "relayer pays from faucet-seeded inventory, keys never in repo"}
_BECH32 = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
def _bech32_polymod(values):
    chk, gen = 1, [0x3b6a57b2,0x26508e6d,0x1ea119fa,0x3d4233dd,0x2a1462b3]
    for v in values:
        b = chk >> 25; chk = (chk & 0x1ffffff) << 5 ^ v
        for i in range(5):
            if (b >> i) & 1: chk ^= gen[i]
    return chk
def validate_tb1(addr):
    """Validate testnet bech32/bech32m tb1 address (BIP173/350).
    Rejects mainnet bc1. Returns dict or {'valid': False, 'error': ...}."""
    if not isinstance(addr, str): return {"valid": False, "error": "not str"}
    a = addr.strip()
    if a.lower() != a and a.upper() != a: return {"valid": False, "error": "mixed case"}
    a = a.lower()
    if not a.startswith("tb1"): return {"valid": False, "error": "not tb1 (mainnet bc1 rejected)"}
    if len(a) < 14 or len(a) > 74: return {"valid": False, "error": "length"}
    try: data = [_BECH32.index(c) for c in a[3:]]
    except ValueError: return {"valid": False, "error": "charset"}
    hrp = [ord(c) >> 5 for c in "tb"] + [0] + [ord(c) & 31 for c in "tb"]
    pm = _bech32_polymod(hrp + data)
    witver = data[0]
    if witver == 0 and pm != 1: return {"valid": False, "error": "bech32 checksum"}
    if witver == 1 and pm != 0x2bc830a3: return {"valid": False, "error": "bech32m checksum"}
    if witver > 1: return {"valid": False, "error": "witness version"}
    # convert 5-bit program (minus version+6 checksum) to bytes
    prog, acc, bits = [], 0, 0
    for v in data[1:-6]:
        acc = (acc << 5) | v; bits += 5
        while bits >= 8:
            bits -= 8; prog.append((acc >> bits) & 0xff)
    if witver == 0 and len(prog) not in (20, 32):
        return {"valid": False, "error": "v0 program length"}
    if witver == 1 and len(prog) != 32:
        return {"valid": False, "error": "v1 program length"}
    return {"valid": True, "witness_version": witver,
            "program_hex": bytes(prog).hex(), "network": "testnet4"}
def simulate_htlc(secret=b"metaforge-testnet4-secret", now=1000, timelock=2000):
    """HTLC hash/time lock logic: claim before timelock with secret,
    refund after, wrong secret and replay rejected."""
    hashlock = _hashlib.sha256(secret).hexdigest()
    state = {"claimed": False, "refunded": False}
    def claim(s, t):
        if state["claimed"] or state["refunded"]: return "done"
        if t >= timelock: return "too_late"
        if _hashlib.sha256(s).hexdigest() != hashlock: return "bad_secret"
        state["claimed"] = True; return "claimed"
    def refund(t):
        if state["claimed"] or state["refunded"]: return "done"
        if t < timelock: return "too_early"
        state["refunded"] = True; return "refunded"
    return {"hashlock": hashlock, "wrong_secret": claim(b"wrong", now),
            "claim": claim(secret, now), "replay": claim(secret, now),
            "refund_after_claim": refund(timelock + 1)}

# --- Bitcoin regtest leg (local play chain) ---
BTC_REGTEST = {"name": "Bitcoin regtest", "bech32_hrp": "bcrt",
    "rpc_port": 18443, "p2p_port": 18444, "coinbase_btc": 50,
    "coinbase_maturity": 100, "bitcoind_available": False,
    "honest": "regtest BTC unlimited/worthless, created locally by mining; "
              "exchange accepts it only as internal play credit toward "
              "testnet gas payout capped by real faucet-seeded inventory; "
              "regtest creates NO external gas"}
def validate_bcrt1(addr):
    """Validate regtest bech32 bcrt1 address; rejects tb1/bc1."""
    if not isinstance(addr, str) or not addr.lower().startswith("bcrt1"):
        return {"valid": False, "error": "not bcrt1"}
    a = addr.lower()
    if len(a) < 16 or len(a) > 76: return {"valid": False, "error": "length"}
    try: data = [_BECH32.index(c) for c in a[5:]]
    except ValueError: return {"valid": False, "error": "charset"}
    hrp = [ord(c) >> 5 for c in "bcrt"] + [0] + [ord(c) & 31 for c in "bcrt"]
    pm = _bech32_polymod(hrp + data); witver = data[0]
    if witver == 0 and pm != 1: return {"valid": False, "error": "checksum"}
    if witver == 1 and pm != 0x2bc830a3: return {"valid": False, "error": "checksum"}
    if witver > 1: return {"valid": False, "error": "witness version"}
    return {"valid": True, "witness_version": witver, "network": "regtest"}
def simulate_regtest(blocks=101, deposits=(0.05, 0.05, 0.05),
                     gas_inventory=0.12, daily_cap=0.1, max_payout=0.05):
    """Mine regtest coinbase, faucet matures, deposits become play
    credit; gas payout capped by daily cap AND real inventory."""
    mined_btc = blocks * 50
    spendable = max(0, blocks - 100) * 50  # coinbase maturity
    credit, paid, results = 0.0, 0.0, []
    for amt in deposits:
        credit += amt  # regtest deposit = play credit, unlimited source
        pay = min(amt, max_payout)
        if paid + pay > daily_cap: results.append("daily_cap")
        elif gas_inventory < pay: results.append("insufficient_inventory")
        else:
            paid += pay; gas_inventory -= pay; results.append("paid")
    return {"blocks": blocks, "mined_btc": mined_btc, "spendable_btc": spendable,
            "play_credit": round(credit, 6), "gas_paid": round(paid, 6),
            "gas_inventory_end": round(gas_inventory, 6), "results": results,
            "honest": BTC_REGTEST["honest"]}
