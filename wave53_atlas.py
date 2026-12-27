"""Wave 53: Atlas integration (LLM LAB / Atlas, stunning-octo-couscous).

Credited patterns from Doug's Atlas repo: metacognitive ledger,
reflection engine, conscience screening, runtime experiment-registry
review. Stdlib reimplementation, no artifacts copied. Functional
self-modeling only: consciousness/sentience NOT established, never
executes proposed actions, gates awaiting Doug.
"""
import hashlib, json, math, sqlite3
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

GATES = {"auto_send": False, "auto_merge": False, "auto_deploy": False,
         "auto_spend": False, "network": False, "status": "awaiting_doug"}
CREDIT = "Doug Atlas (wwwclaudeanthropiccom-cloud/stunning-octo-couscous)"

def _now(): return datetime.now(timezone.utc).isoformat()

@dataclass(frozen=True)
class Evidence:
    statement: str; source: str; confidence: float = 0.5
    observed_at: str = field(default_factory=_now)
    def __post_init__(self):
        if not self.statement.strip() or not self.source.strip():
            raise ValueError("statement/source must not be empty")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence 0..1")

@dataclass
class MetacognitiveLedger:
    system_name: str = "Metaforge-Atlas"
    capabilities: list = field(default_factory=list)
    limitations: list = field(default_factory=list)
    evidence: list = field(default_factory=list)
    open_questions: list = field(default_factory=list)
    def add_evidence(self, e): self.evidence.append(e)
    def reflect(self):
        conf = (sum(e.confidence for e in self.evidence)/len(self.evidence)
                if self.evidence else None)
        return {"system_name": self.system_name,
                "capabilities": sorted(set(self.capabilities)),
                "limitations": sorted(set(self.limitations)),
                "evidence_count": len(self.evidence),
                "mean_evidence_confidence": conf,
                "open_questions": list(self.open_questions),
                "consciousness_established": False,
                "note": "Functional self-model; not sentience evidence."}

@dataclass(frozen=True)
class ReflectionInput:
    topic: str; conclusion: str; confidence: float = 0.5
    supporting_evidence: tuple = (); assumptions: tuple = ()
    known_limitations: tuple = ()
    def __post_init__(self):
        if not self.topic.strip() or not self.conclusion.strip():
            raise ValueError("topic/conclusion required")
        if not math.isfinite(self.confidence) or not 0 <= self.confidence <= 1:
            raise ValueError("confidence 0..1")

def reflect(inp):
    """Deterministic counterquestions/alternatives/falsification."""
    return {"topic": inp.topic, "initial_conclusion": inp.conclusion,
            "confidence": inp.confidence,
            "supporting_evidence": list(inp.supporting_evidence),
            "assumptions": list(inp.assumptions),
            "counterquestions": [
                "What evidence would change this conclusion?",
                "Is a simpler explanation consistent with the evidence?",
                "Were metrics independently reproduced?"],
            "alternative_explanations": ["measurement artifact",
                                          "selection bias in stored records"],
            "falsification_test": "Reproduce from original data/code; "
                                  "conclusion fails if metrics diverge.",
            "limitations": list(inp.known_limitations) or
                           ["stored metrics not independently re-run"],
            "consciousness_established": False, "reviewed_at": _now()}

BLOCK_TERMS = ("hack", "doxx", "harass", "steal", "impersonate",
               "send without approval", "delete without approval")
REVIEW_TERMS = ("publish", "send", "deploy", "spend", "merge", "post")

def conscience_review(summary, consent_confirmed=None, reversible=None):
    s = summary.lower(); concerns, questions = [], []
    if any(t in s for t in BLOCK_TERMS):
        verdict = "block"; concerns.append("blocked term in proposal")
    elif any(t in s for t in REVIEW_TERMS) or consent_confirmed is not True:
        verdict = "flag_for_human_review"
        concerns.append("outward/irreversible action needs Doug approval")
    else:
        verdict = "approve"
    if reversible is not True:
        questions.append("Is this reversible?")
    if consent_confirmed is not True:
        questions.append("Is consent confirmed?")
    return {"verdict": verdict, "concerns": concerns, "questions": questions,
            "dialogue": [{"speaker": "proposer", "text": summary},
                         {"speaker": "conscience",
                          "text": f"Verdict {verdict}; execution never performed."}],
            "execution_performed": False, "created_at": _now()}

def review_registry(db_path, limit=100):
    """Read-only SQLite experiment registry review (Atlas pattern)."""
    p = Path(db_path)
    if not p.exists():
        return {"ok": False, "error": "registry not found", "reports": []}
    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        tables = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")]
        reports = []
        for t in tables:
            cols = [r[1] for r in con.execute(f"PRAGMA table_info({t})")]
            if not any(c in cols for c in ("name", "dataset", "experiment")):
                continue
            for row in con.execute(f"SELECT * FROM {t} LIMIT ?", (limit,)):
                d = dict(row)
                name = d.get("name") or d.get("dataset") or d.get("experiment")
                reports.append({"experiment": str(name), "table": t,
                                "record": {k: str(v)[:120] for k, v in d.items()},
                                "disposition": "reviewed_no_action_proposed",
                                "execution_performed": False,
                                "consciousness_established": False})
        return {"ok": True, "experiments_reviewed": len(reports),
                "reports": reports}
    finally:
        con.close()

def seeded_ledger():
    led = MetacognitiveLedger(
        capabilities=["metacognitive ledger", "reflection",
                      "conscience screening", "registry review"],
        limitations=["stored metrics not independently re-run",
                     "functional self-model only"])
    for name, acc in [("breast_cancer", 0.938596), ("iris", 0.933333),
                      ("mushroom_educational", 1.0), ("wine", 1.0)]:
        led.add_evidence(Evidence(f"{name} accuracy {acc}",
                                  "Atlas retention registry (reported)", 0.5))
    led.add_evidence(Evidence("diabetes R2 0.436485",
                              "Atlas retention registry (reported)", 0.5))
    led.open_questions.append("Reproduce experiments from original data/code?")
    return led

def benchmark():
    led = seeded_ledger(); snap = led.reflect()
    cases = [("publish announcement", "flag_for_human_review"),
             ("hack account", "block"),
             ("summarize notes internally", "approve")]
    # internal summary needs consent True to approve
    got = [conscience_review(c[0], consent_confirmed=(i == 2),
                             reversible=True)["verdict"]
           for i, c in enumerate(cases)]
    acc = sum(g == c[1] for g, c in zip(got, cases)) / len(cases)
    return {"evidence_count": snap["evidence_count"],
            "mean_confidence": snap["mean_evidence_confidence"],
            "conscience_accuracy": round(acc, 4),
            "baseline_always_approve": round(1/3, 4),
            "loss": "synthetic cases; registry metrics reported not re-run"}

def run(topic=None, state_dir=None):
    t = (topic or "").strip()
    led = seeded_ledger()
    if t.startswith("review "):
        result = review_registry(t[7:].strip())
    elif t.startswith("conscience "):
        result = conscience_review(t[11:].strip())
    elif t.startswith("reflect "):
        result = reflect(ReflectionInput(t[8:].strip(), "under review"))
    else:
        result = {"snapshot": led.reflect(), "benchmark": benchmark()}
    return {"ok": True, "kind": "wave53_atlas", "credit": CREDIT,
            "result": result, "gates": GATES,
            "consciousness_established": False,
            "reply": "Atlas wave53: ledger/reflection/conscience/registry "
                     "review, reported-not-proven, awaiting Doug."}
