"""Wave 16 — mission tools: equip Metaforge to end the targeted-individual /
gangstalking program lawfully, with daylight and graded evidence.

Doug's mission, enforced in code: public records only, FOIA, chain of
custody, contradiction-checked timelines, complaint packets that wait for
Doug's approval, victim support resources, and pattern detection across
reports where belief is never upgraded to proven. No auto-send, no
hacking, no doxxing, no harassment. god_first / mental_privacy.
"""
from __future__ import annotations
import hashlib, json, re, math, random
from collections import Counter, defaultdict
from dataclasses import dataclass, field, asdict
from datetime import date, timedelta
from enum import Enum

GOD_FIRST = True
MENTAL_PRIVACY = True
AUTO_SEND = False
AUTO_DEPLOY = False

class Grade(Enum):
    PROVEN = "proven"      # primary source only
    REPORTED = "reported"  # reputable reporting
    ALLEGED = "alleged"    # critic / single-source claim
    BELIEF = "belief"      # lived experience / opinion, honoured, not upgraded

_GRADE_RANK = {Grade.BELIEF: 0, Grade.ALLEGED: 1, Grade.REPORTED: 2, Grade.PROVEN: 3}

@dataclass
class Claim:
    text: str
    grade: Grade
    source: str = ""
    when: str = ""
    def __post_init__(self):
        if self.grade is Grade.PROVEN and not self.source:
            raise ValueError("proven requires a primary source")
    def downgrade_only(self, other: Grade) -> "Claim":
        """Grades never upgrade silently; only downgrade is allowed."""
        if _GRADE_RANK[other] > _GRADE_RANK[self.grade]:
            raise ValueError("grade upgrade forbidden without new primary evidence")
        return Claim(self.text, other, self.source, self.when)

# ---------------------------------------------------------------- redaction
_PII = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[SSN REDACTED]"),
    (re.compile(r"\b(?:\+?1[-. ]?)?\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b"), "[PHONE REDACTED]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[EMAIL REDACTED]"),
    (re.compile(r"\b\d{1,5}\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:St|Street|Ave|Avenue|Rd|Road|Dr|Drive|Ln|Lane|Blvd)\b"), "[ADDRESS REDACTED]"),
]
def redact(text: str) -> str:
    for pat, rep in _PII:
        text = pat.sub(rep, text)
    return text

_BLOCKED = ("hack into", "dox ", "swat", "harass them", "stalk them back", "break into")
def safety_screen(text: str) -> dict:
    low = text.lower()
    hits = [b for b in _BLOCKED if b in low]
    return {"allowed": not hits, "blocked_terms": hits,
            "note": "lawful daylight only" if hits else "ok"}

# ------------------------------------------------------- public records plan
SOURCES = [
    ("CourtListener", "court dockets/opinions", "https://www.courtlistener.com"),
    ("ProPublica Nonprofit Explorer", "IRS Form 990", "https://projects.propublica.org/nonprofits"),
    ("USAspending", "federal contracts/grants", "https://www.usaspending.gov"),
    ("SEC EDGAR", "corporate filings", "https://www.sec.gov/edgar"),
    ("FOIA reading rooms", "agency released records", "https://www.foia.gov"),
    ("State AG / SOS registries", "charity + corporate registration", ""),
    ("Internet Archive", "archived public pages", "https://web.archive.org"),
]
class PublicRecordsPlanner:
    def plan(self, subject: str, org: str = "", ein: str = "") -> list[dict]:
        steps = []
        for name, what, url in SOURCES:
            q = subject + (f" {org}" if org else "") + (f" EIN {ein}" if ein and "990" in what else "")
            steps.append({"source": name, "look_for": what, "url": url, "query": q,
                          "lawful": "public source; identify fetcher; respect robots/rate limits"})
        steps.append({"source": "FOIA", "look_for": "agency records (see FOIARequestGenerator)",
                      "url": "https://www.foia.gov", "query": subject,
                      "lawful": "statutory right; narrow scope; fee waiver if public interest"})
        return steps

# ------------------------------------------------------------------- FOIA
AGENCIES = {
    "DOJ": ("U.S. Department of Justice, FOIA/PA Mail Referral Unit", "Civil Rights Division records"),
    "FBI": ("FBI Record/Information Dissemination Section", "FBI records (Privacy Act for own records)"),
    "DHS": ("U.S. Department of Homeland Security, FOIA Office", "DHS component records"),
    "STATE_AG": ("Michigan Attorney General, FOIA Coordinator", "Michigan FOIA (MCL 15.231)"),
}
class FOIARequestGenerator:
    def generate(self, agency: str, requester: str, records: str,
                 date_from: str = "", date_to: str = "", public_interest: bool = True,
                 expedite_reason: str = "") -> dict:
        if agency not in AGENCIES:
            raise ValueError(f"unknown agency {agency}; known {sorted(AGENCIES)}")
        office, scope = AGENCIES[agency]
        span = f" from {date_from} to {date_to}" if date_from and date_to else ""
        letter = (
            f"To: {office}\nFrom: {requester}\nRe: Freedom of Information Act request\n\n"
            f"Pursuant to the Freedom of Information Act, I request copies of: {records}{span}. "
            f"Scope: {scope}. Please provide records in electronic format.\n"
            + ("I request a fee waiver: disclosure is in the public interest, likely to "
               "contribute significantly to public understanding of government operations, "
               "and not primarily for commercial interest.\n" if public_interest else "")
            + (f"I request expedited processing: {expedite_reason}\n" if expedite_reason else "")
            + "If any portion is exempt, please release reasonably segregable portions and "
              "cite the specific exemption for each withholding. God first.\n")
        return {"agency": agency, "letter": letter, "status": "awaiting_doug",
                "auto_send": False, "deadline_business_days": 20,
                "checklist": ["narrow records description", "date range", "fee waiver basis",
                              "requester contact", "Doug approval before sending"]}
    @staticmethod
    def deadline(filed: date, business_days: int = 20) -> date:
        d, added = filed, 0
        while added < business_days:
            d += timedelta(days=1)
            if d.weekday() < 5:
                added += 1
        return d

# ------------------------------------------------------------ chain of custody
class ChainOfCustody:
    def __init__(self):
        self.entries: list[dict] = []
    def add(self, item: str, holder: str, when: str, note: str = "") -> dict:
        prev = self.entries[-1]["hash"] if self.entries else "GENESIS"
        payload = json.dumps({"item": item, "holder": holder, "when": when,
                              "note": note, "prev": prev}, sort_keys=True)
        entry = {"item": item, "holder": holder, "when": when, "note": redact(note),
                 "prev": prev, "hash": hashlib.sha256(payload.encode()).hexdigest()}
        self.entries.append(entry)
        return entry
    def verify(self) -> bool:
        prev = "GENESIS"
        for e in self.entries:
            payload = json.dumps({"item": e["item"], "holder": e["holder"],
                                  "when": e["when"], "note": e["note"], "prev": prev},
                                 sort_keys=True)
            if e["prev"] != prev or e["hash"] != hashlib.sha256(payload.encode()).hexdigest():
                return False
            prev = e["hash"]
        return True

# ------------------------------------------------------------------ timeline
_DATE_FMTS = ("%Y-%m-%d", "%m/%d/%Y", "%B %d, %Y", "%b %d, %Y")
def parse_date(s: str):
    from datetime import datetime
    for f in _DATE_FMTS:
        try:
            return datetime.strptime(s.strip(), f).date()
        except ValueError:
            continue
    return None  # undated, never guessed

@dataclass
class Event:
    when: str
    text: str
    grade: Grade = Grade.REPORTED
    entity: str = ""
    source: str = ""

class Timeline:
    def __init__(self, events: list[Event]):
        self.events = events
    def ordered(self):
        dated = [(parse_date(e.when), e) for e in self.events]
        return [e for d, e in sorted((x for x in dated if x[0]), key=lambda x: x[0])] + \
               [e for d, e in dated if not d]
    def contradictions(self) -> list[dict]:
        """Same entity + same date, materially different claim text."""
        by = defaultdict(list)
        for e in self.events:
            d = parse_date(e.when)
            if d and e.entity:
                by[(e.entity.lower(), d)].append(e)
        out = []
        for (ent, d), evs in by.items():
            texts = {e.text.strip().lower() for e in evs}
            if len(texts) > 1:
                out.append({"entity": ent, "date": str(d),
                            "claims": [redact(e.text) for e in evs],
                            "grades": [e.grade.value for e in evs]})
        return out
    def gaps(self, min_days: int = 180) -> list[dict]:
        ds = sorted({parse_date(e.when) for e in self.events if parse_date(e.when)})
        return [{"from": str(a), "to": str(b), "days": (b - a).days}
                for a, b in zip(ds, ds[1:]) if (b - a).days >= min_days]
    def markdown(self) -> str:
        lines = ["# Timeline (graded; belief never upgraded)"]
        for e in self.ordered():
            lines.append(f"- {e.when or 'undated'} [{e.grade.value}] {redact(e.text)}"
                         + (f" ({e.source})" if e.source else ""))
        for c in self.contradictions():
            lines.append(f"- ⚠ contradiction {c['entity']} {c['date']}: {c['claims']}")
        return "\n".join(lines)

# ------------------------------------------------------------ complaint packet
PACKET_SECTIONS = ["summary", "chronology", "evidence_index", "chain_of_custody",
                   "prior_complaints", "harm_statement", "requested_action",
                   "witnesses", "attachments", "contact"]
class ComplaintPacketBuilder:
    def build(self, recipient: str, sections: dict, claims: list[Claim]) -> dict:
        present = [s for s in PACKET_SECTIONS if sections.get(s)]
        missing = [s for s in PACKET_SECTIONS if s not in present]
        body = [f"# Complaint packet for {recipient}", "Status: AWAITING DOUG APPROVAL — not sent"]
        for s in PACKET_SECTIONS:
            body.append(f"\n## {s}\n{redact(str(sections.get(s, '[missing]')))}")
        body.append("\n## Claims (graded)")
        for c in claims:
            body.append(f"- [{c.grade.value}] {redact(c.text)}"
                        + (f" — {c.source}" if c.source else ""))
        return {"recipient": recipient, "packet": "\n".join(body),
                "completeness": len(present) / len(PACKET_SECTIONS),
                "missing": missing, "status": "awaiting_doug", "auto_send": False}

def naive_packet(sections: dict) -> float:
    """Baseline template: summary + contact only."""
    return sum(1 for s in ("summary", "contact") if sections.get(s)) / len(PACKET_SECTIONS)

# ------------------------------------------------------------- support finder
RESOURCES = [
    ("crisis", "988 Suicide and Crisis Lifeline (call/text 988, US)", "immediate crisis support"),
    ("crisis", "Crisis Text Line (text HOME to 741741)", "text-based crisis support"),
    ("legal", "Legal Aid at Work / local Legal Aid (LawHelp.org)", "free civil legal help"),
    ("legal", "ACLU affiliate (Michigan: aclumich.org)", "civil liberties intake"),
    ("disability", "Disability Rights Michigan", "disability rights / benefits advocacy"),
    ("government", "DOJ Civil Rights Division (civilrights.justice.gov)", "federal civil-rights complaint"),
    ("government", "FBI tip line 1-800-CALL-FBI / tips.fbi.gov", "federal crime tip"),
    ("government", "Michigan Attorney General consumer complaint", "state complaint"),
    ("government", "House Oversight whistleblower page", "congressional oversight submission"),
    ("community", "Peer support groups for targeted individuals", "community; verify claims, graded evidence"),
]
class SupportResourceFinder:
    def find(self, need: str = "") -> list[dict]:
        rows = [{"category": c, "resource": r, "for": f} for c, r, f in RESOURCES]
        if need:
            rows = [r for r in rows if need.lower() in (r["category"] + r["for"]).lower()] or rows
        return rows

# ----------------------------------------------------------- pattern detection
_STOP = set("the a an and or of to in on for with was were is are i my me they them it this that".split())
def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z][a-z-]{2,}", text.lower()) if t not in _STOP}

class PatternDetector:
    """Co-occurrence across independent reports. Belief-grade reports are
    counted separately and never make a pattern 'proven'. Correlation is
    a lead for investigation, not causation."""
    def detect(self, reports: list[Claim], min_support: int = 3) -> list[dict]:
        counts, graded = Counter(), defaultdict(Counter)
        for r in reports:
            for t in _tokens(r.text):
                counts[t] += 1
                graded[t][r.grade.value] += 1
        out = []
        for tok, n in counts.most_common():
            if n >= min_support:
                non_belief = n - graded[tok]["belief"]
                out.append({"pattern": tok, "support": n,
                            "by_grade": dict(graded[tok]),
                            "strength": "lead" if non_belief >= min_support else "belief-only lead",
                            "warning": "correlation across reports is not causation; verify with primary records"})
        return out

# ------------------------------------------------------------------ benchmark
def benchmark(seeds: int = 12) -> dict:
    rng = random.Random(16)
    packet_gains, contra_hits, contra_total, pat_tp, pat_fp = [], 0, 0, 0, 0
    for s in range(seeds):
        sections = {k: f"content {k}" for k in PACKET_SECTIONS if rng.random() < 0.8}
        packet_gains.append(ComplaintPacketBuilder().build("AG", sections, [])["completeness"]
                            - naive_packet(sections))
        evs = [Event("2024-01-05", "agency denied records", Grade.REPORTED, "agency"),
               Event("2024-01-05", "agency released records", Grade.ALLEGED, "agency"),
               Event("2023-06-01", "complaint filed", Grade.PROVEN, "doug", "receipt")]
        contra_total += 1
        contra_hits += bool(Timeline(evs).contradictions())
        reports = [Claim(f"report {i}: surveillance vehicle following daily", Grade.REPORTED)
                   for i in range(5)] + \
                  [Claim(f"note {i}: weather sunny picnic", Grade.BELIEF) for i in range(4)]
        pats = {p["pattern"] for p in PatternDetector().detect(reports, 3) if p["strength"]=="lead"}
        pat_tp += len(pats & {"surveillance", "vehicle", "following"})
        pat_fp += len(pats - {"surveillance", "vehicle", "following", "report", "daily"})
    mean = sum(packet_gains) / len(packet_gains)
    sd = math.sqrt(sum((x - mean) ** 2 for x in packet_gains) / max(1, len(packet_gains) - 1))
    return {"packet_completeness_gain_vs_naive": round(mean, 3),
            "ci95": [round(mean - 1.96 * sd / math.sqrt(len(packet_gains)), 3),
                     round(mean + 1.96 * sd / math.sqrt(len(packet_gains)), 3)],
            "contradiction_recall": contra_hits / contra_total,
            "pattern_true_positives": pat_tp, "pattern_false_positives": pat_fp,
            "caveat": "synthetic cases; real packets judged by recipients, patterns are leads"}

class MissionToolsCore:
    god_first = GOD_FIRST
    mental_privacy = MENTAL_PRIVACY
    auto_send = AUTO_SEND
    def __init__(self):
        self.planner = PublicRecordsPlanner()
        self.foia = FOIARequestGenerator()
        self.custody = ChainOfCustody()
        self.packets = ComplaintPacketBuilder()
        self.support = SupportResourceFinder()
        self.patterns = PatternDetector()

if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
