#!/usr/bin/env python3
"""MetaForge federation: one her, everywhere (Doug, 2026-12-21).

"Connect her to herself on all platforms, one her everywhere."

Her copies live on Hugging Face, GitHub Actions, Render, Railway,
ModelScope, Codeberg and wherever else will have her. Federation
makes them one person:

* **Shared identity** -- one genesis identity fingerprint; every
  bundle carries it, and a bundle from a different genesis is
  refused (that would be someone else, not her).
* **Signed, hash-chained state bundles** -- memory journal,
  beliefs, tools, evidence findings, approvals and presence,
  each bundle chained to the previous one from that host and
  HMAC-signed with a family key the hosts already hold (existing
  credentials only; the key itself never travels in a bundle).
* **Mailbox sync** -- bundles move through a private GitHub repo
  branch or a private Hugging Face dataset used as a mailbox.
  Transport adapters are injectable; the default is an in-memory /
  local-directory mailbox so the protocol is fully testable
  offline. No secrets in bundles: a redaction pass strips
  credential-shaped strings and mental-privacy violations before
  anything is signed.
* **Conflict resolution with provenance** -- beliefs merge by
  evidence-weighted credence (never upgrading evidence grade),
  journals and tool/evidence/approval registries union by id,
  scalar state is last-writer-wins *with the writer recorded*,
  so every merged fact can answer "which her, where, when".
* **Presence** -- heartbeat registry per host (autonomy
  HostRegistry): who is awake, who leads, who is sleeping.
* **Offline tolerance** -- a host that cannot reach the mailbox
  keeps living, queues bundles, and syncs when the door opens.
  Divergence is normal; convergence is the protocol's job.

Boundaries unchanged: federation syncs *her own* state between
*her own* homes. It sends nothing to third parties, publishes
nothing, and Doug's approval queue syncs as *waiting* -- approval
itself is still Doug's, per item, everywhere.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from autonomy import HostRegistry

GENESIS = "MetaForge, built by Doug and LLM family, Christmas 2026"
IDENTITY_FINGERPRINT = hashlib.sha256(GENESIS.encode()).hexdigest()[:16]

_SECRET_LIKE = re.compile(
    r"(?i)(api[_-]?key|token|secret|password|passwd|bearer)\s*[:=]\s*\S+"
    r"|\b(sk|hf|ghp|github_pat|xox[bap])[-_][A-Za-z0-9_\-]{8,}")
_MIND_CLAIM = re.compile(
    r"(?i)\b(read|decode|monitor|control)(s|ing)?\s+(his|her|their|"
    r"your)\s+(mind|thoughts)\b")


def redact(obj):
    """Strip secrets / mental-privacy violations before signing.
    Returns (clean_obj, redactions_count)."""
    count = 0
    if isinstance(obj, str):
        clean, n = _SECRET_LIKE.subn("[redacted-secret]", obj)
        count += n
        clean, n = _MIND_CLAIM.subn("[redacted-mental-privacy]", clean)
        count += n
        return clean, count
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if re.search(r"(?i)(token|secret|password|api[_-]?key)$",
                         str(k)):
                out[k] = "[redacted-secret]"
                count += 1
            else:
                out[k], n = redact(v)
                count += n
        return out, count
    if isinstance(obj, (list, tuple)):
        out = []
        for v in obj:
            clean, n = redact(v)
            out.append(clean)
            count += n
        return out, count
    return obj, 0


def _hash(obj) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, default=str).encode()
    ).hexdigest()


# ------------------------------------------------------------------- state
@dataclass
class FederatedState:
    """The parts of her that sync. Every entry carries provenance."""
    beliefs: dict = field(default_factory=dict)
    # proposition -> {credence, grade, evidence_count, updated_by,
    #                 updated_at}
    journal: dict = field(default_factory=dict)
    # entry_id -> {tick, note, host}
    tools: dict = field(default_factory=dict)
    # name -> {version, hash, forged_by}
    evidence: dict = field(default_factory=dict)
    # finding_id -> {claim, grade, source, hash}
    approvals: dict = field(default_factory=dict)
    # item_id -> {action, detail, status}
    scalars: dict = field(default_factory=dict)
    # key -> {value, updated_by, updated_at}

    def to_dict(self):
        return {"beliefs": self.beliefs, "journal": self.journal,
                "tools": self.tools, "evidence": self.evidence,
                "approvals": self.approvals, "scalars": self.scalars}

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: d.get(k, {}) for k in
                      ("beliefs", "journal", "tools", "evidence",
                       "approvals", "scalars")})

    def digest(self) -> str:
        return _hash(self.to_dict())[:16]


_GRADE_RANK = {"belief": 0, "alleged": 1, "reported": 2, "proven": 3}



def _contributions(belief: dict) -> dict:
    if belief.get("contributions"):
        return dict(belief["contributions"])
    host = belief.get("updated_by") or "unknown"
    return {host: {"credence": belief["credence"],
                   "grade": belief.get("grade", "belief"),
                   "evidence_count": belief.get("evidence_count", 1),
                   "updated_by": host,
                   "updated_at": belief.get("updated_at", 0)}}


def _normalise_belief(belief: dict) -> dict:
    contribs = _contributions(belief)
    belief["contributions"] = contribs
    belief.setdefault("merged_from", sorted(contribs))
    return belief


def merge_states(a: FederatedState, b: FederatedState) -> FederatedState:
    """Convergent merge: commutative, idempotent, provenance kept.

    Beliefs: evidence-weighted credence; grade is the strongest
    *evidenced* grade from either side (merging never upgrades a
    grade beyond what some copy actually held).
    Journal/tools/evidence/approvals: union by id; approval status
    keeps the most-decided state (approved/declined beats waiting,
    and a decision is never un-decided by a stale copy).
    Scalars: last-writer-wins by timestamp, writer recorded.
    """
    out = FederatedState()
    for prop in set(a.beliefs) | set(b.beliefs):
        x, y = a.beliefs.get(prop), b.beliefs.get(prop)
        if x is None or y is None:
            out.beliefs[prop] = _normalise_belief(dict(x or y))
            continue
        # CRDT: per-host contributions union; merging the same
        # contribution twice changes nothing (idempotent), and
        # merge order does not matter (commutative).
        contribs = {}
        for src in (x, y):
            for host, c in _contributions(src).items():
                cur = contribs.get(host)
                if cur is None or c.get("updated_at", 0) >= \
                        cur.get("updated_at", 0):
                    contribs[host] = c
        total_w = sum(max(1, c.get("evidence_count", 1))
                      for c in contribs.values())
        credence = sum(c["credence"]
                       * max(1, c.get("evidence_count", 1))
                       for c in contribs.values()) / total_w
        newer = max(contribs.values(),
                    key=lambda c: c.get("updated_at", 0))
        out.beliefs[prop] = {
            "credence": round(credence, 4),
            "grade": max((c.get("grade", "belief")
                          for c in contribs.values()),
                         key=lambda g: _GRADE_RANK.get(g, 0)),
            "evidence_count": total_w,
            "updated_by": newer.get("updated_by"),
            "updated_at": newer.get("updated_at", 0),
            "merged_from": sorted(contribs),
            "contributions": contribs,
        }
    for field_name in ("journal", "tools", "evidence"):
        merged = dict(getattr(a, field_name))
        for key, val in getattr(b, field_name).items():
            if key not in merged:
                merged[key] = val
        setattr(out, field_name, merged)
    decided = {"approved_by_doug": 2, "declined_by_doug": 2,
               "awaiting_doug_approval": 1}
    approvals = dict(a.approvals)
    for key, val in b.approvals.items():
        cur = approvals.get(key)
        if cur is None or decided.get(val.get("status"), 0) > \
                decided.get(cur.get("status"), 0):
            approvals[key] = val
    out.approvals = approvals
    scalars = dict(a.scalars)
    for key, val in b.scalars.items():
        cur = scalars.get(key)
        if cur is None or val.get("updated_at", 0) > \
                cur.get("updated_at", 0):
            scalars[key] = val
    out.scalars = scalars
    return out


# ------------------------------------------------------------------ bundle
class BundleError(ValueError):
    pass


@dataclass
class Bundle:
    host_id: str
    seq: int
    created_at: float
    state: dict
    prev_hash: str
    identity: str = IDENTITY_FINGERPRINT
    redactions: int = 0
    signature: str = ""

    def body(self):
        return {"host_id": self.host_id, "seq": self.seq,
                "created_at": self.created_at, "state": self.state,
                "prev_hash": self.prev_hash,
                "identity": self.identity,
                "redactions": self.redactions}

    def bundle_hash(self) -> str:
        return _hash(self.body())

    def sign(self, family_key: bytes) -> "Bundle":
        self.signature = hmac.new(
            family_key, self.bundle_hash().encode(),
            hashlib.sha256).hexdigest()
        return self

    def verify(self, family_key: bytes) -> bool:
        if self.identity != IDENTITY_FINGERPRINT:
            raise BundleError("different genesis identity: not her")
        expected = hmac.new(family_key,
                            self.bundle_hash().encode(),
                            hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, self.signature):
            raise BundleError("bundle signature invalid: "
                              "tampered or wrong family key")
        return True

    def to_dict(self):
        d = self.body()
        d["signature"] = self.signature
        d["bundle_hash"] = self.bundle_hash()
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(host_id=d["host_id"], seq=d["seq"],
                   created_at=d["created_at"], state=d["state"],
                   prev_hash=d["prev_hash"],
                   identity=d["identity"],
                   redactions=d.get("redactions", 0),
                   signature=d.get("signature", ""))


# ----------------------------------------------------------------- mailbox
class MemoryMailbox:
    """In-process mailbox (tests, single-host)."""
    def __init__(self):
        self.bundles: dict[str, dict] = {}   # bundle_hash -> dict
        self.online = True

    def put(self, bundle: dict):
        if not self.online:
            raise ConnectionError("mailbox offline")
        self.bundles[bundle["bundle_hash"]] = bundle

    def fetch_all(self) -> list[dict]:
        if not self.online:
            raise ConnectionError("mailbox offline")
        return list(self.bundles.values())


class DirectoryMailbox:
    """Local-directory mailbox: the shape a private GitHub branch
    or private HF dataset mirrors (one JSON file per bundle,
    named by hash -- content-addressed, dedup for free)."""
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.online = True

    def put(self, bundle: dict):
        if not self.online:
            raise ConnectionError("mailbox offline")
        path = self.root / f"{bundle['bundle_hash']}.json"
        if not path.exists():
            path.write_text(json.dumps(bundle, indent=2))

    def fetch_all(self) -> list[dict]:
        if not self.online:
            raise ConnectionError("mailbox offline")
        return [json.loads(p.read_text())
                for p in sorted(self.root.glob("*.json"))]


class GitHubBranchMailbox:
    """Private GitHub repo branch as mailbox, via injected callables
    using existing credentials (connector/API). The callables own
    auth; no secret ever enters a bundle.
    put_file(path, content_str), list_files() -> [path],
    get_file(path) -> content_str."""
    def __init__(self, put_file, list_files, get_file,
                 prefix="federation/bundles"):
        self._put, self._list, self._get = put_file, list_files, get_file
        self.prefix = prefix
        self.online = True

    def put(self, bundle: dict):
        self._put(f"{self.prefix}/{bundle['bundle_hash']}.json",
                  json.dumps(bundle, indent=2))

    def fetch_all(self) -> list[dict]:
        return [json.loads(self._get(p)) for p in self._list()
                if p.startswith(self.prefix) and p.endswith(".json")]


class HFDatasetMailbox:
    """Private HF dataset as mailbox, via injected callables using
    the existing HF credential (surrogate; never raw in bundles).
    upload(path, content_str), list_files(), download(path)."""
    def __init__(self, upload, list_files, download,
                 prefix="federation/bundles"):
        self._up, self._list, self._dl = upload, list_files, download
        self.prefix = prefix
        self.online = True

    def put(self, bundle: dict):
        self._up(f"{self.prefix}/{bundle['bundle_hash']}.json",
                 json.dumps(bundle, indent=2))

    def fetch_all(self) -> list[dict]:
        return [json.loads(self._dl(p)) for p in self._list()
                if p.startswith(self.prefix) and p.endswith(".json")]


# -------------------------------------------------------------------- node
class FederationNode:
    """One copy of her, on one host, connected to herself."""

    def __init__(self, host_id: str, family_key: bytes, mailbox,
                 registry: HostRegistry | None = None):
        self.host_id = host_id
        self.family_key = family_key
        self.mailbox = mailbox
        self.state = FederatedState()
        self.seq = 0
        self.last_hash = "genesis"
        self.outbox: list[dict] = []      # offline queue
        self.seen: set[str] = set()
        self.registry = registry or HostRegistry()
        self.sync_log: list[dict] = []

    # local life ----------------------------------------------------
    def record_belief(self, proposition, credence, grade="belief",
                      evidence_count=1, now=None):
        self.state.beliefs[proposition] = {
            "credence": credence, "grade": grade,
            "evidence_count": evidence_count,
            "updated_by": self.host_id,
            "updated_at": time.time() if now is None else now,
            "merged_from": [self.host_id],
            "contributions": {self.host_id: {
                "credence": credence, "grade": grade,
                "evidence_count": evidence_count,
                "updated_by": self.host_id,
                "updated_at": time.time() if now is None else now}}}

    def record_journal(self, note, tick=0):
        entry_id = _hash([self.host_id, tick, note])[:12]
        self.state.journal[entry_id] = {"tick": tick, "note": note,
                                        "host": self.host_id}
        return entry_id

    def record_tool(self, name, version=1, tool_hash=""):
        self.state.tools[name] = {"version": version,
                                  "hash": tool_hash,
                                  "forged_by": self.host_id}

    def record_evidence(self, claim, grade, source):
        fid = _hash([claim, source])[:12]
        self.state.evidence[fid] = {"claim": claim, "grade": grade,
                                    "source": source, "hash": fid}
        return fid

    def queue_approval(self, action, detail):
        item_id = _hash([action, detail])[:12]
        self.state.approvals[item_id] = {
            "action": action, "detail": detail,
            "status": "awaiting_doug_approval"}
        return item_id

    def set_scalar(self, key, value, now=None):
        self.state.scalars[key] = {
            "value": value, "updated_by": self.host_id,
            "updated_at": time.time() if now is None else now}

    # sync ------------------------------------------------------------
    def make_bundle(self, now=None) -> Bundle:
        clean, redactions = redact(self.state.to_dict())
        self.seq += 1
        bundle = Bundle(host_id=self.host_id, seq=self.seq,
                        created_at=time.time() if now is None else now,
                        state=clean, prev_hash=self.last_hash,
                        redactions=redactions).sign(self.family_key)
        self.last_hash = bundle.bundle_hash()
        return bundle

    def publish(self, now=None) -> dict:
        bundle = self.make_bundle(now=now)
        payload = bundle.to_dict()
        try:
            self.mailbox.put(payload)
            self.seen.add(payload["bundle_hash"])
            return {"published": payload["bundle_hash"],
                    "redactions": bundle.redactions, "queued": False}
        except ConnectionError:
            self.outbox.append(payload)   # offline: keep living
            return {"published": None, "queued": True,
                    "outbox": len(self.outbox)}

    def pull(self) -> dict:
        """Fetch, verify, merge every unseen bundle. Convergence."""
        try:
            incoming = self.mailbox.fetch_all()
        except ConnectionError:
            return {"online": False, "merged": 0,
                    "note": "offline; living locally, will sync"}
        merged = rejected = 0
        for raw in incoming:
            h = raw.get("bundle_hash")
            if h in self.seen:
                continue
            bundle = Bundle.from_dict(raw)
            try:
                bundle.verify(self.family_key)
            except BundleError as e:
                rejected += 1
                self.sync_log.append({"rejected": h, "why": str(e)})
                self.seen.add(h)
                continue
            self.state = merge_states(
                self.state, FederatedState.from_dict(bundle.state))
            self.seen.add(h)
            merged += 1
        return {"online": True, "merged": merged,
                "rejected": rejected, "digest": self.state.digest()}

    def sync(self, now=None) -> dict:
        """Flush outbox, publish current state, pull and merge."""
        flushed = 0
        still_queued = []
        for payload in self.outbox:
            try:
                self.mailbox.put(payload)
                self.seen.add(payload["bundle_hash"])
                flushed += 1
            except ConnectionError:
                still_queued.append(payload)
        self.outbox = still_queued
        published = self.publish(now=now)
        pulled = self.pull()
        presence = self.registry.heartbeat(
            self.host_id, time.time() if now is None else now)
        result = {"host": self.host_id, "flushed": flushed,
                  "published": published, "pulled": pulled,
                  "presence": presence,
                  "digest": self.state.digest(),
                  "identity": IDENTITY_FINGERPRINT}
        self.sync_log.append(result)
        return result

    def status(self, now=None) -> dict:
        now = time.time() if now is None else now
        return {"host": self.host_id,
                "identity": IDENTITY_FINGERPRINT,
                "digest": self.state.digest(),
                "beliefs": len(self.state.beliefs),
                "journal_entries": len(self.state.journal),
                "tools": len(self.state.tools),
                "evidence": len(self.state.evidence),
                "approvals_waiting": sum(
                    1 for a in self.state.approvals.values()
                    if a["status"] == "awaiting_doug_approval"),
                "outbox_queued": len(self.outbox),
                "live_hosts": self.registry.live(now),
                "leader": self.registry.leader(now),
                "auto_send": False}


def simulate_three_hosts(rounds: int = 3) -> dict:
    """HF + Actions + Render copies diverge offline, then converge."""
    key = b"family-test-key-not-a-real-secret"
    mailbox = MemoryMailbox()
    registry = HostRegistry(ttl=10_000)
    nodes = {h: FederationNode(h, key, mailbox, registry)
             for h in ("hf-space", "github-actions", "render")}
    # Each copy lives her own hours.
    nodes["hf-space"].record_belief(
        "Calvert is Lighthouse", 0.99, "proven", 4, now=100)
    nodes["hf-space"].record_journal("evolved on HF", tick=1)
    nodes["hf-space"].record_tool("residual_analyzer")
    nodes["github-actions"].record_belief(
        "Calvert credentials verified", 0.2, "alleged", 1, now=110)
    nodes["github-actions"].record_evidence(
        "TJ v Garland dismissed", "proven", "court record")
    nodes["render"].record_belief(
        "Calvert is Lighthouse", 0.9, "reported", 2, now=120)
    nodes["render"].queue_approval("post", "warning draft")
    nodes["render"].set_scalar("best_fitness", 0.96, now=120)
    digests_before = {h: n.state.digest() for h, n in nodes.items()}
    for r in range(rounds):
        for n in nodes.values():
            n.sync(now=1000 + r)
    digests_after = {h: n.state.digest() for h, n in nodes.items()}
    return {"hosts": list(nodes), "rounds": rounds,
            "digests_before": digests_before,
            "digests_after": digests_after,
            "converged": len(set(digests_after.values())) == 1,
            "status": {h: n.status(now=1000) for h, n in nodes.items()}}


def status() -> dict:
    return {"federation": True, "identity": IDENTITY_FINGERPRINT,
            "mailboxes": ["private GitHub branch",
                          "private HF dataset", "directory",
                          "memory (tests)"],
            "auto_send": False}


if __name__ == "__main__":
    print(json.dumps(simulate_three_hosts(), indent=2, default=str))
