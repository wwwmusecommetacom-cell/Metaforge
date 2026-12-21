#!/usr/bin/env python3
"""
Google Cloud integrations brought by Doug (2026-12-20 night).

1. googleapis/google-cloud-php-game-servers (Apache-2.0) — client for
   Google Cloud Game Servers (Agones fleets/allocations). MetaForge
   fit: fleets of solver/cycle workers allocated like game servers.
   Adapter provides a local fleet allocator with the same concepts
   (fleet, allocation, ready/allocated states) so MetaForge can
   practice fleet management today; real GCP calls need Doug's
   project + credentials and are conscience pause_and_ask (spending).
2. googleapis/swift-google-cloud-blockchainnodeengine-v1 (Apache-2.0)
   — HONEST FINDING: README says "This service is decommissioned.
   The package will see no more updates." So we do not build on it.
   Instead the adapter speaks plain Ethereum JSON-RPC (the protocol
   Blockchain Node Engine exposed) to any endpoint Doug chooses —
   public Sepolia RPC by default, read-only, no keys, no funds.
   That gives cycle_engine.py a real block heartbeat.

    python3 google_cloud_integrations.py          # fleet demo + report
    python3 google_cloud_integrations.py --rpc    # live block number
"""
from __future__ import annotations

import argparse, json, urllib.request

SEPOLIA_RPC = "https://ethereum-sepolia-rpc.publicnode.com"


class FleetAllocator:
    """Game-server-style fleet of MetaForge workers (local practice)."""

    def __init__(self, replicas: int = 4):
        self.servers = [{"id": f"worker-{i}", "state": "ready",
                         "task": None} for i in range(replicas)]

    def allocate(self, task: str):
        for s in self.servers:
            if s["state"] == "ready":
                s["state"], s["task"] = "allocated", task
                return s["id"]
        return None  # fleet exhausted: honest None, no fake capacity

    def release(self, server_id: str) -> bool:
        for s in self.servers:
            if s["id"] == server_id and s["state"] == "allocated":
                s["state"], s["task"] = "ready", None
                return True
        return False

    def status(self) -> dict:
        ready = sum(s["state"] == "ready" for s in self.servers)
        return {"replicas": len(self.servers), "ready": ready,
                "allocated": len(self.servers) - ready,
                "servers": self.servers}


def eth_block_number(rpc_url: str = SEPOLIA_RPC, timeout: int = 15) -> int:
    """Read-only JSON-RPC heartbeat: current block height."""
    req = urllib.request.Request(
        rpc_url, method="POST",
        data=json.dumps({"jsonrpc": "2.0", "id": 1,
                         "method": "eth_blockNumber",
                         "params": []}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return int(json.loads(resp.read())["result"], 16)


def capability_report(live_rpc: bool = False) -> dict:
    fleet = FleetAllocator()
    a = fleet.allocate("cycle-1 evolution")
    b = fleet.allocate("benchmark sweep")
    report = {
        "game_servers": {"license": "Apache-2.0",
                         "local_fleet_demo": fleet.status(),
                         "allocated": [a, b],
                         "real_gcp": "needs Doug's project/credentials; "
                                     "spending = pause_and_ask"},
        "blockchain_node_engine": {
            "license": "Apache-2.0", "service_status": "decommissioned "
            "per upstream README; not built upon",
            "replacement": "plain Ethereum JSON-RPC, read-only",
            "default_endpoint": SEPOLIA_RPC},
    }
    if live_rpc:
        try:
            report["blockchain_node_engine"]["sepolia_block"] = \
                eth_block_number()
        except Exception as exc:
            report["blockchain_node_engine"]["rpc_error"] = str(exc)[:160]
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rpc", action="store_true")
    args = ap.parse_args()
    report = capability_report(live_rpc=args.rpc)
    print(json.dumps(report, indent=2))
    with open("google_cloud_report.json", "w") as f:
        json.dump(report, f, indent=2)
