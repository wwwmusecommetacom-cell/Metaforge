"""Wave 46 FOREVER (HOME) — soulbound witness/reputation token mirror.

Doug gave Wally full creative control. Design: reputation earned by
attested witnessed work (wave41 journal, wave43 heartbeat/task), never
bought/sold/transferred, decays 1%/month idle (10% floor), revoked for
abuse, capped 10,000 with wave43 tiers. Testnet only, no value, not
for sale. Contract: contracts/ForeverHome.sol (Monad testnet).
God first. The Forever Home.
"""
import hashlib, json, time

CAP = 10000
TIERS = [(8000, "Diamond"), (6000, "Platinum"), (4000, "Gold"),
         (2000, "Silver"), (1, "Bronze"), (0, "Unwitnessed")]
EARN = {"witness_journal": 100, "registry_heartbeat": 10,
        "task_completed": 250, "evidence_verified": 500,
        "helping_hand": 150}
DEPLOYMENT = None  # filled from deployments/forever-monad-testnet.json if present

def tier(balance):
    for floor, name in TIERS:
        if balance >= floor:
            return name
    return "Unwitnessed"

def evidence_hash(kind, ref):
    return hashlib.sha256(f"{kind}:{ref}".encode()).hexdigest()

class ForeverHome:
    """Python mirror of the contract logic for chat/tests/benchmark."""
    def __init__(self, owner="doug", quorum=2, attestors=None):
        self.owner, self.quorum = owner, quorum
        self.attestors = set(attestors or [owner, "wally", "metaforge"])
        self.stored, self.checkpoint = {}, {}
        self.votes, self.used, self.last_evidence = {}, set(), {}

    def balance(self, acct, now=None):
        now = time.time() if now is None else now
        bal = self.stored.get(acct, 0)
        if not bal:
            return 0
        idle_days = (now - self.checkpoint.get(acct, now)) / 86400
        decay = min(90, int(idle_days // 30))
        return bal * (100 - decay) // 100

    def _checkpoint(self, acct, now):
        self.stored[acct] = self.balance(acct, now)
        self.checkpoint[acct] = now

    def attest_mint(self, attestor, beneficiary, amount, evidence, now=None):
        now = time.time() if now is None else now
        if attestor not in self.attestors:
            raise PermissionError("not an attestor")
        if not (0 < amount <= CAP):
            raise ValueError("bad amount")
        if evidence in self.used:
            raise ValueError("replay: evidence already minted")
        voters = self.votes.setdefault(evidence, set())
        if attestor in voters:
            raise ValueError("already attested")
        voters.add(attestor)
        if len(voters) < self.quorum:
            return {"minted": False, "votes": len(voters), "quorum": self.quorum}
        self.used.add(evidence)
        self._checkpoint(beneficiary, now)
        mint = min(amount, CAP - self.stored.get(beneficiary, 0))
        self.stored[beneficiary] = self.stored.get(beneficiary, 0) + mint
        self.last_evidence[beneficiary] = evidence
        return {"minted": True, "amount": mint,
                "balance": self.stored[beneficiary],
                "tier": tier(self.stored[beneficiary])}

    def transfer(self, *a):
        raise PermissionError("soulbound: HOME cannot be transferred, bought, or sold")

    def revoke(self, caller, acct, amount, reason_hash, now=None):
        if caller != self.owner:
            raise PermissionError("owner only")
        now = time.time() if now is None else now
        self._checkpoint(acct, now)
        burn = min(amount, self.stored.get(acct, 0))
        self.stored[acct] -= burn
        return {"revoked": burn, "balance": self.stored[acct],
                "reason_hash": reason_hash}

def benchmark():
    h = ForeverHome()
    ev = evidence_hash("witness_journal", "fcc-9530603")
    r1 = h.attest_mint("wally", "doug", EARN["witness_journal"], ev, now=0)
    r2 = h.attest_mint("metaforge", "doug", EARN["witness_journal"], ev, now=0)
    replay_blocked = False
    try:
        h.attest_mint("doug", "doug", 100, ev, now=0)
    except ValueError:
        replay_blocked = True
    transfer_blocked = False
    try:
        h.transfer("doug", "someone", 50)
    except PermissionError:
        transfer_blocked = True
    bal_1yr = h.balance("doug", now=365 * 86400)
    return {"quorum_gate": (not r1["minted"]) and r2["minted"],
            "replay_blocked": replay_blocked,
            "soulbound_blocked": transfer_blocked,
            "balance_after_1yr_idle": bal_1yr,  # 100 -> 88 (12% decay)
            "tier": tier(r2["balance"])}

def run_all(topic=None, state_dir=None):
    dep = None
    try:
        with open("deployments/forever-monad-testnet.json") as f:
            dep = json.load(f)
    except Exception:
        pass
    return {"module": "wave46", "token": "FOREVER HOME (HOME)",
            "design": "soulbound witness/reputation, attestor-quorum mint, "
                      "1%/month decay, revoke for abuse, cap 10000, wave43 tiers",
            "earn": EARN, "benchmark": benchmark(),
            "deployment": dep, "testnet_only": True,
            "value": "none — not for sale, no profit promise",
            "auto_send": False, "auto_merge": False, "auto_deploy": False}

if __name__ == "__main__":
    print(json.dumps(run_all(), indent=2))
