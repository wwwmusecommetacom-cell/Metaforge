"""Wave 39: Metaforge token + escrow + ETH testnet mempool.

Doug direction Dec 25 2026: create/deploy on TESTNET only, get
testnet ETH started, Monad testnet option, mempool explorer.
NO mainnet, NO hype/sell, NO real funds. Token has no value.
References inspected/reimplemented: NomicFoundation/hardhat,
alchemyplatform/escrow-hardhat (ISC, arbiter pattern),
hardhat-token-remix (MIT), monad-developers/hardhat-monad (MIT,
chain 10143). God first. Nothing deploys without Doug's gate;
deploy script itself refuses non-testnet chainIds.
"""
from __future__ import annotations
from pathlib import Path

GOD_FIRST = True; MENTAL_PRIVACY = True
AUTO_SEND = False; AUTO_MERGE = False; AUTO_DEPLOY = False
NETWORK = False; MAINNET = False; FOR_SALE = False
VERSION = "wave39-testnet-1"
ROOT = Path(__file__).parent

NETWORKS = {
    "sepolia": {"chain_id": 11155111,
                "rpc": "https://ethereum-sepolia-rpc.publicnode.com",
                "faucets": ["https://www.alchemy.com/faucets/ethereum-sepolia",
                            "https://faucet.quicknode.com/ethereum/sepolia",
                            "https://cloud.google.com/application/web3/faucet/ethereum/sepolia"]},
    "baseSepolia": {"chain_id": 84532, "rpc": "https://sepolia.base.org",
                    "faucets": ["https://www.alchemy.com/faucets/base-sepolia"]},
    "monadTestnet": {"chain_id": 10143,
                     "rpc": "https://testnet-rpc.monad.xyz",
                     "faucets": ["https://faucet.monad.xyz"]},
}
DEPLOYER_PUBLIC = "0xF7E81DA77fb51379f16c043C1AF00916F5CD2aFa"
FILES = ["contracts/MetaforgeToken.sol", "contracts/MetaforgeEscrow.sol",
         "hardhat.config.js", "scripts/deploy.js", "scripts/mempool.js",
         "mempool.html", "test-hardhat/wave39.test.js"]


def status():
    present = {f: (ROOT / f).exists() for f in FILES}
    return {"module": "wave39", "version": VERSION, "testnet_only": True,
            "mainnet": False, "for_sale": False, "value": "none",
            "networks": NETWORKS, "deployer_public": DEPLOYER_PUBLIC,
            "files": present, "all_files_present": all(present.values()),
            "deploy_state": "ready-to-deploy; awaiting faucet testnet ETH "
                            "to deployer_public (Doug claims, may need "
                            "faucet account/captcha)",
            "one_command": "PRIVATE_KEY=<env> npx hardhat run "
                           "scripts/deploy.js --network sepolia",
            "mempool": "node scripts/mempool.js sepolia | mempool.html",
            "auto_send": False, "auto_merge": False,
            "auto_deploy": False, "network": False}


def benchmark():
    s = status()
    return {"module": "wave39", "files_present": sum(s["files"].values()),
            "networks": len(NETWORKS),
            "losses": ["testnet token has no value and is not for sale",
                       "faucet ETH not yet arrived; most faucets need "
                       "account/captcha Doug must do himself",
                       "unaudited contracts; testnet learning only"],
            "auto_send": False, "auto_merge": False, "network": False}


def run_all(state_dir=None):
    return {"module": "wave39", "version": VERSION, "status": status(),
            "benchmark": benchmark(), "auto_send": False,
            "auto_merge": False, "auto_deploy": False, "network": False}


if __name__ == "__main__":
    import json
    print(json.dumps(run_all(), indent=2))
