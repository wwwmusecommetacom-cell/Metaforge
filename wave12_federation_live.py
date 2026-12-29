"""Wave 12 federation-live: one Metaforge, connected to herself everywhere.

Host registry (Railway / HF Space / ModelScope / GitHub Actions /
Framagit+Codeberg pending), signed enhancement bundles (code hash,
benchmark, provenance — never secrets), federation mailbox sharing,
leader election + heartbeat, CRDT conflict merge, enhancement
propagation with Doug gate for external deploy, injectable health
poller (Railway /health real URL), sync-status dashboard data.

Boundaries: private, stdlib, god_first / mental_privacy, no secrets in
bundles, auto_send=False, auto_deploy=False (external deploy needs
Doug). This wave's PR merge was Doug-authorized; nothing here deploys
or sends by itself.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import random
import re
import time
import urllib.request
from dataclasses import dataclass, field

try:
    from federation import MemoryMailbox
    from federation import redact as _federation_redact

    def redact(obj):
        clean, _n = _federation_redact(obj)
        return clean
except Exception:  # pragma: no cover - standalone fallback
    class MemoryMailbox:  # type: ignore
        def __init__(self):
            self._items = []
        def put(self, bundle):
            self._items.append(bundle)
        def fetch_all(self):
            return list(self._items)
    def redact(obj):
        return obj

VALUES = ("god_first", "mental_privacy")
AUTO_SEND = False
AUTO_DEPLOY = False

_SECRET_RE = re.compile(
    r"(api[_-]?key|secret|token|password|passwd|bearer|private[_-]?key|"
    r"sk-[A-Za-z0-9]{8,}|ghp_[A-Za-z0-9]{8,}|hf_[A-Za-z0-9]{8,})", re.I)


def _canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      default=str).encode()


def _hash(obj) -> str:
    return hashlib.sha256(_canon(obj)).hexdigest()


def contains_secret(obj) -> bool:
    return bool(_SECRET_RE.search(json.dumps(obj, default=str)))


# ---------------------------------------------------------------- hosts
@dataclass
class Host:
    host_id: str
    kind: str
    url: str = ""
    health_url: str = ""
    status: str = "pending"      # live | private | pending | blocked
    priority: int = 0
    last_heartbeat: float = 0.0
    term: int = 0

    def alive(self, now: float, ttl: float = 120.0) -> bool:
        return self.status in ("live", "private") and \
            (now - self.last_heartbeat) <= ttl

    def to_dict(self):
        return dict(self.__dict__)


def default_hosts(now: float = 0.0) -> list[Host]:
    return [
        Host("railway", "railway",
             "https://metaforge-production.up.railway.app",
             "https://metaforge-production.up.railway.app/health",
             "live", priority=50, last_heartbeat=now),
        Host("hf-space", "huggingface",
             "https://huggingface.co/spaces/CHATGPT369/Metaforge",
             "", "private", priority=40, last_heartbeat=now),
        Host("modelscope", "modelscope",
             "https://modelscope.ai/studios/DouglasShaneDavis/Metaforge",
             "", "private", priority=30, last_heartbeat=now),
        Host("github-actions", "github",
             "https://github.com/wwwmusecommetacom-cell/Metaforge",
             "", "private", priority=20, last_heartbeat=now),
        Host("framagit", "framagit", "https://framagit.org/chatgpt369",
             "", "pending", priority=10),
        Host("codeberg", "codeberg", "https://codeberg.org",
             "", "pending", priority=5),
    ]


class HostRegistry:
    def __init__(self, hosts=None):
        self.hosts = {h.host_id: h for h in (hosts or default_hosts())}

    def register(self, host: Host):
        self.hosts[host.host_id] = host
        return host

    def heartbeat(self, host_id: str, now: float, term: int | None = None):
        h = self.hosts[host_id]
        h.last_heartbeat = now
        if term is not None:
            h.term = max(h.term, term)
        if h.status == "pending":
            h.status = "private"
        return h

    def alive_hosts(self, now: float, ttl: float = 120.0):
        return [h for h in self.hosts.values() if h.alive(now, ttl)]

    def elect_leader(self, now: float, ttl: float = 120.0):
        alive = self.alive_hosts(now, ttl)
        if not alive:
            return None
        return max(alive, key=lambda h: (h.term, h.priority, h.host_id))

    def to_dict(self):
        return [h.to_dict() for h in self.hosts.values()]


# ------------------------------------------------------- enhancement bundle
class BundleError(ValueError):
    pass


@dataclass
class EnhancementBundle:
    title: str
    origin_host: str
    code_hash: str
    benchmark: dict = field(default_factory=dict)
    provenance: dict = field(default_factory=dict)
    parents: list = field(default_factory=list)
    lamport: int = 0
    created_at: float = 0.0
    files: dict = field(default_factory=dict)   # path -> sha256, no code/secrets
    signature: str = ""

    @property
    def bundle_id(self) -> str:
        return _hash(self.body())[:16]

    def body(self):
        return {"title": self.title, "origin_host": self.origin_host,
                "code_hash": self.code_hash, "benchmark": self.benchmark,
                "provenance": self.provenance, "parents": sorted(self.parents),
                "lamport": self.lamport, "created_at": self.created_at,
                "files": self.files}

    def sign(self, family_key: bytes):
        if contains_secret(self.body()):
            raise BundleError("secret-like content refused in bundle")
        self.signature = hmac.new(family_key, _canon(self.body()),
                                  hashlib.sha256).hexdigest()
        return self

    def verify(self, family_key: bytes) -> bool:
        if contains_secret(self.body()):
            return False
        expect = hmac.new(family_key, _canon(self.body()),
                          hashlib.sha256).hexdigest()
        return hmac.compare_digest(expect, self.signature or "")

    def score(self) -> float:
        b = self.benchmark or {}
        return float(b.get("delta", b.get("score", 0.0)))

    def to_dict(self):
        d = self.body()
        d["bundle_id"] = self.bundle_id
        d["signature"] = self.signature
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(title=d["title"], origin_host=d["origin_host"],
                   code_hash=d["code_hash"], benchmark=d.get("benchmark", {}),
                   provenance=d.get("provenance", {}),
                   parents=d.get("parents", []), lamport=d.get("lamport", 0),
                   created_at=d.get("created_at", 0.0),
                   files=d.get("files", {}), signature=d.get("signature", ""))


def make_bundle(title, origin_host, code_text="", benchmark=None,
                provenance=None, parents=None, lamport=0, now=0.0,
                files=None, family_key=b"family"):
    file_hashes = {p: hashlib.sha256(c.encode()).hexdigest()
                   for p, c in (files or {}).items()}
    b = EnhancementBundle(
        title=title, origin_host=origin_host,
        code_hash=hashlib.sha256(code_text.encode()).hexdigest(),
        benchmark=redact(benchmark or {}),
        provenance=redact(provenance or {"by": "family"}),
        parents=list(parents or []), lamport=lamport, created_at=now,
        files=file_hashes)
    return b.sign(family_key)


# ------------------------------------------------------------------- CRDT
def merge_enhancements(a: dict, b: dict):
    """Union merge; same-id conflict resolved deterministically by
    (benchmark score, lamport, bundle hash); loser kept as conflict record.
    Commutative and idempotent."""
    out = dict(a)
    conflicts = []
    for bid, bundle in b.items():
        if bid not in out:
            out[bid] = bundle
        elif out[bid].to_dict() != bundle.to_dict():
            cur, new = out[bid], bundle
            key = lambda x: (x.score(), x.lamport, _hash(x.body()))
            winner, loser = (new, cur) if key(new) > key(cur) else (cur, new)
            out[bid] = winner
            conflicts.append({"bundle_id": bid,
                              "kept": winner.origin_host,
                              "dropped": loser.origin_host})
    return out, conflicts


# ------------------------------------------------------------------- node
class FederationLiveNode:
    def __init__(self, host_id, family_key, mailbox, registry=None):
        self.host_id = host_id
        self.family_key = family_key
        self.mailbox = mailbox
        self.registry = registry or HostRegistry()
        self.enhancements: dict[str, EnhancementBundle] = {}
        self.applied: set[str] = set()
        self.staged: dict[str, EnhancementBundle] = {}
        self.approval_queue: list[dict] = []   # external deploy: Doug gate
        self.conflicts: list[dict] = []
        self.lamport = 0
        self.journal: list[dict] = []
        self._journal_hash = "genesis"

    def _log(self, event, detail=""):
        entry = {"event": event, "detail": detail, "host": self.host_id,
                  "prev": self._journal_hash}
        entry["hash"] = _hash(entry)
        self._journal_hash = entry["hash"]
        self.journal.append(entry)

    def heartbeat(self, now):
        return self.registry.heartbeat(self.host_id, now)

    def leader(self, now):
        lead = self.registry.elect_leader(now)
        return lead.host_id if lead else None

    def originate(self, title, code_text="", benchmark=None, provenance=None,
                  files=None, now=0.0):
        self.lamport += 1
        b = make_bundle(title, self.host_id, code_text, benchmark,
                        provenance, parents=sorted(self.applied),
                        lamport=self.lamport, now=now, files=files,
                        family_key=self.family_key)
        self.enhancements[b.bundle_id] = b
        self.staged[b.bundle_id] = b
        self._log("originate", b.bundle_id)
        return b

    def publish(self):
        # Anti-entropy: republish every known bundle each sync, so a
        # healed partition converges even if the original publish
        # happened while split. Mailbox is content-addressed/deduped.
        n = 0
        for b in list(self.enhancements.values()):
            self.mailbox.put({"kind": "enhancement",
                              "bundle_hash": _hash(b.body()),
                              "bundle": b.to_dict()})
            n += 1
        self.staged.clear()
        self._log("publish", str(n))
        return n

    def pull(self):
        got = rejected = 0
        for item in self.mailbox.fetch_all():
            if item.get("kind") != "enhancement":
                continue
            try:
                b = EnhancementBundle.from_dict(item["bundle"])
            except Exception:
                rejected += 1
                continue
            if not b.verify(self.family_key):
                rejected += 1
                continue
            self.lamport = max(self.lamport, b.lamport)
            merged, conflicts = merge_enhancements(
                self.enhancements, {b.bundle_id: b})
            if merged != self.enhancements or b.bundle_id not in self.enhancements:
                got += 1
            self.enhancements = merged
            self.conflicts.extend(conflicts)
        self._log("pull", f"got={got} rejected={rejected}")
        return {"got": got, "rejected": rejected}

    def apply_staged(self, min_delta: float = 0.0):
        """Apply internally only if benchmark does not regress and tests
        passed; external deploy always queues for Doug (auto_deploy False)."""
        applied, queued = [], []
        for bid, b in sorted(self.enhancements.items()):
            if bid in self.applied:
                continue
            tests_ok = bool((b.benchmark or {}).get("tests_passed", True))
            if tests_ok and b.score() >= min_delta:
                self.applied.add(bid)
                applied.append(bid)
                self.approval_queue.append(
                    {"action": "external_deploy", "bundle_id": bid,
                     "title": b.title, "status": "awaiting_doug",
                     "auto_deploy": AUTO_DEPLOY, "auto_send": AUTO_SEND})
                queued.append(bid)
        self._log("apply", ",".join(applied))
        return {"applied": applied, "queued_for_doug": queued}

    def sync(self, now=0.0):
        self.heartbeat(now)
        published = self.publish()
        pulled = self.pull()
        applied = self.apply_staged()
        return {"published": published, **pulled, **applied,
                "leader": self.leader(now), "digest": self.digest()}

    def digest(self):
        return _hash({"enhancements": sorted(self.enhancements),
                      "applied": sorted(self.applied)})[:16]

    def dashboard(self, now=0.0):
        return {
            "host": self.host_id, "leader": self.leader(now),
            "hosts": self.registry.to_dict(),
            "enhancements": len(self.enhancements),
            "applied": len(self.applied),
            "pending_doug_approvals": len(
                [q for q in self.approval_queue
                 if q["status"] == "awaiting_doug"]),
            "conflicts": self.conflicts, "digest": self.digest(),
            "auto_send": AUTO_SEND, "auto_deploy": AUTO_DEPLOY,
            "values": list(VALUES),
        }


# ------------------------------------------------------------ health poller
def _default_fetcher(url, timeout=10):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")


class HealthPoller:
    """Injectable fetcher for tests; default hits the real health URL."""
    def __init__(self, fetcher=None):
        self.fetcher = fetcher or _default_fetcher

    def poll_host(self, host: Host):
        if not host.health_url:
            return {"host": host.host_id, "checked": False,
                    "reason": "no health url"}
        try:
            status, body = self.fetcher(host.health_url)
            ok = status == 200 and '"ok"' in body.replace(" ", "")
            return {"host": host.host_id, "checked": True, "ok": ok,
                    "status_code": status}
        except Exception as e:  # network down is data, not a crash
            return {"host": host.host_id, "checked": True, "ok": False,
                    "error": type(e).__name__}

    def poll_all(self, registry: HostRegistry):
        return [self.poll_host(h) for h in registry.hosts.values()]


# --------------------------------------------------------------- benchmark
def _simulate(strategy, seed, rounds=8, partition_rounds=3):
    rng = random.Random(seed)
    key = b"family-test-key"
    mailbox = MemoryMailbox()
    reg = HostRegistry(default_hosts(now=1000.0))
    host_ids = ["railway", "hf-space", "modelscope",
                "github-actions", "framagit"]
    nodes = {h: FederationLiveNode(h, key, mailbox, reg) for h in host_ids}
    # each host originates one enhancement
    for i, h in enumerate(host_ids):
        nodes[h].originate(f"enh-{i}", code_text=f"code {i}",
                           benchmark={"delta": 0.01 * i, "tests_passed": True},
                           now=1000.0)
    total = len(host_ids)
    converged_at = None
    for rnd in range(rounds):
        partitioned = rnd < partition_rounds
        groups = [host_ids[:2], host_ids[2:]] if partitioned else [host_ids]
        if strategy == "federation":
            # mailbox per partition group, healed after partition_rounds
            boxes = [MemoryMailbox() for _ in groups]
            for gi, group in enumerate(groups):
                for h in group:
                    nodes[h].mailbox = boxes[gi]
                    nodes[h].publish()
                for h in group:
                    nodes[h].pull()
                    nodes[h].apply_staged()
        elif strategy == "gossip":
            for group in groups:
                for h in group:
                    peer = rng.choice(group)
                    merged, _ = merge_enhancements(
                        nodes[h].enhancements, nodes[peer].enhancements)
                    nodes[h].enhancements = merged
                    nodes[h].apply_staged()
        elif strategy == "no-sync":
            for h in host_ids:
                nodes[h].apply_staged()
        frac = sum(len(n.enhancements) for n in nodes.values()) / \
            (total * len(host_ids))
        if frac >= 1.0 and converged_at is None:
            converged_at = rnd + 1
    frac = sum(len(n.enhancements) for n in nodes.values()) / \
        (total * len(host_ids))
    digests = {n.digest() for n in nodes.values()}
    return {"coverage": frac, "converged_at": converged_at or rounds + 1,
            "identical_digest": len(digests) == 1}


def _bootstrap_ci(diffs, seed=0, n=2000):
    if not diffs:
        return [0.0, 0.0]
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(diffs) for _ in diffs) / len(diffs)
                   for _ in range(n))
    return [means[int(0.025 * n)], means[int(0.975 * n) - 1]]


def benchmark(seeds=30):
    res = {s: [_simulate(s, seed) for seed in range(seeds)]
           for s in ("federation", "gossip", "no-sync")}
    out = {}
    for s, runs in res.items():
        out[s] = {
            "coverage_mean": sum(r["coverage"] for r in runs) / seeds,
            "converged_at_mean": sum(r["converged_at"] for r in runs) / seeds,
            "identical_digest_rate":
                sum(r["identical_digest"] for r in runs) / seeds,
        }
    for base in ("gossip", "no-sync"):
        diffs = [res["federation"][i]["coverage"] - res[base][i]["coverage"]
                 for i in range(seeds)]
        out[f"federation_vs_{base}"] = {
            "coverage_delta_mean": sum(diffs) / seeds,
            "ci95": _bootstrap_ci(diffs),
            "wins": sum(1 for d in diffs if d > 0),
            "losses": sum(1 for d in diffs if d < 0),
            "ties": sum(1 for d in diffs if d == 0),
            "rounds_saved_mean": sum(
                res[base][i]["converged_at"]
                - res["federation"][i]["converged_at"]
                for i in range(seeds)) / seeds,
        }
    out["seeds"] = seeds
    out["hosts"] = 5
    out["partition"] = "2/3 split for 3 rounds, then heal"
    out["caveat"] = ("simulated mailbox/gossip mechanism test; live "
                     "cross-host latency and platform limits need "
                     "measurement on real hosts")
    return out


def status():
    reg = HostRegistry(default_hosts(now=time.time()))
    return {"hosts": reg.to_dict(), "auto_send": AUTO_SEND,
            "auto_deploy": AUTO_DEPLOY, "values": list(VALUES)}


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
