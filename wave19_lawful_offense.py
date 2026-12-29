"""Wave 19 — lawful offense for Metaforge.

Advocacy offense, lawful only: media outreach planning, public-records
pressure campaign scheduling, legal complaint escalation, FOIA appeal /
lawsuit-readiness checklists, graded narrative counter-messaging, coalition
building, and whistleblower protection.

Guardrails (god_first / mental_privacy): no hacking, harassment, doxxing,
spam, astroturfing, or impersonation. Nothing is auto-sent: every external
step is gated on Doug's approval (auto_send=False, auto_deploy=False).
Claims about named people must be graded proven/reported/alleged/belief;
factual assertions require a primary source, opinion is labeled opinion.
This module is planning support, not legal advice.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

GOD_FIRST = True
MENTAL_PRIVACY = True
AUTO_SEND = False
AUTO_DEPLOY = False

BLOCKED_TERMS = ("hack", "dox", "harass", "spam blast", "astroturf",
                 "impersonate", "swat", "threaten", "blackmail")
GRADES = ("proven", "reported", "alleged", "belief")


def _check_lawful(text: str) -> None:
    low = text.lower()
    for term in BLOCKED_TERMS:
        # word-boundary match so describing "harassment" (the harm being
        # investigated) is allowed while instructing to "harass" is not
        if re.search(rf"\b{re.escape(term)}\b", low):
            raise ValueError(f"unlawful action blocked: {term}")


@dataclass
class GradedClaim:
    text: str
    grade: str = "belief"
    source: str | None = None

    def __post_init__(self):
        if self.grade not in GRADES:
            raise ValueError(f"bad grade {self.grade}")
        if self.grade == "proven" and not self.source:
            raise ValueError("proven claims require a primary source")

    def render(self) -> str:
        if self.grade == "proven":
            return f"{self.text} (source: {self.source})"
        if self.grade == "belief":
            return f"In my opinion, {self.text}"
        return f"{self.text} ({self.grade})"


# ---------------------------------------------------------------- media
@dataclass
class Outlet:
    name: str
    beat: str
    reach: float          # 0..1 audience scale
    credibility: float    # 0..1
    fit: float            # 0..1 topic fit
    public_contact: bool = True   # only publicly listed contacts, never private data


class MediaOutreachPlanner:
    """Personalized, capped, opt-out-respecting outreach planning. No spam."""

    def __init__(self, max_contacts_per_week: int = 5):
        self.max_contacts_per_week = max_contacts_per_week
        self.opted_out: set[str] = set()

    def opt_out(self, outlet_name: str) -> None:
        self.opted_out.add(outlet_name)

    def score(self, o: Outlet) -> float:
        return 0.45 * o.fit + 0.30 * o.credibility + 0.25 * o.reach

    def plan(self, outlets: list[Outlet], claims: list[GradedClaim],
             weeks: int = 4) -> dict:
        usable = [o for o in outlets if o.public_contact
                  and o.name not in self.opted_out]
        ranked = sorted(usable, key=self.score, reverse=True)
        schedule, idx = [], 0
        for week in range(1, weeks + 1):
            batch = ranked[idx:idx + self.max_contacts_per_week]
            idx += len(batch)
            for o in batch:
                schedule.append({
                    "week": week, "outlet": o.name, "beat": o.beat,
                    "score": round(self.score(o), 4),
                    "pitch": [c.render() for c in claims],
                    "personalized": True, "status": "awaiting_doug",
                    "followups": [7, 14],  # days, max two, then stop
                })
            if idx >= len(ranked):
                break
        return {"schedule": schedule, "auto_send": AUTO_SEND,
                "cap_per_week": self.max_contacts_per_week,
                "excluded_opted_out": sorted(self.opted_out)}


# ------------------------------------------------------- pressure campaign
def add_business_days(start: date, days: int) -> date:
    d, added = start, 0
    while added < days:
        d += timedelta(days=1)
        if d.weekday() < 5:
            added += 1
    return d


class PressureCampaignScheduler:
    """Lawful public-records pressure: deadlines, appeals, oversight, media.

    Every external step requires Doug's approval; cadence is capped so
    follow-up stays persistent, never harassing.
    """

    STEPS = [
        ("foia_filed", 0, "File FOIA / public-records request"),
        ("foia_deadline", 20, "Statutory response deadline (20 business days)"),
        ("foia_appeal", 25, "Administrative appeal if denied/delayed"),
        ("ag_complaint", 30, "State Attorney General complaint"),
        ("oig_referral", 40, "Inspector General referral"),
        ("oversight_packet", 50, "Congressional oversight packet"),
        ("media_pitch", 55, "Media pitch with graded evidence packet"),
        ("public_update", 60, "Public update post (graded claims only)"),
    ]

    def schedule(self, start: date) -> list[dict]:
        out = []
        for key, bd, label in self.STEPS:
            out.append({"step": key, "label": label,
                        "date": add_business_days(start, bd).isoformat(),
                        "business_day_offset": bd,
                        "status": "awaiting_doug", "auto_send": AUTO_SEND})
        return out

    def overdue(self, start: date, today: date, done: set[str]) -> list[str]:
        return [s["step"] for s in self.schedule(start)
                if s["step"] not in done
                and date.fromisoformat(s["date"]) < today]


# ------------------------------------------------------------- escalation
class EscalationLadder:
    RUNGS = [
        ("agency", "Agency FOIA/records officer", 0.0),
        ("appeal", "Administrative appeal", 0.2),
        ("oig", "Inspector General", 0.4),
        ("ag", "State Attorney General", 0.5),
        ("oversight", "Congressional oversight", 0.6),
        ("media", "Media / public record", 0.7),
        ("court_readiness", "Court readiness review with counsel", 0.85),
    ]

    def next_rung(self, evidence_strength: float, completed: set[str]) -> dict:
        for key, label, threshold in self.RUNGS:
            if key not in completed:
                ready = evidence_strength >= threshold
                return {"rung": key, "label": label, "threshold": threshold,
                        "evidence_strength": evidence_strength,
                        "ready": ready,
                        "gap": round(max(0.0, threshold - evidence_strength), 3),
                        "status": "awaiting_doug"}
        return {"rung": None, "label": "ladder complete", "ready": True,
                "status": "awaiting_doug"}


class FOIAAppealReadiness:
    """Checklist scoring. Planning support only — not legal advice."""

    ITEMS = {
        "request_copy": "Copy of original request kept",
        "tracking_number": "Agency tracking number recorded",
        "deadline_passed": "20-business-day deadline passed or denial received",
        "denial_letter": "Denial / redaction letter kept (if any)",
        "appeal_drafted": "Appeal drafted citing exemptions challenged",
        "fee_waiver": "Fee-waiver basis documented",
        "exhaustion": "Administrative remedies exhausted or constructive denial",
        "counsel_review": "Counsel / legal-aid review scheduled",
        "records_log": "Chain-of-custody log of all correspondence",
    }

    def assess(self, have: set[str]) -> dict:
        have = have & set(self.ITEMS)
        score = len(have) / len(self.ITEMS)
        return {"score": round(score, 4),
                "missing": [self.ITEMS[k] for k in self.ITEMS if k not in have],
                "appeal_ready": score >= 0.55,
                "lawsuit_ready": score >= 0.85 and "exhaustion" in have
                                 and "counsel_review" in have,
                "disclaimer": "planning support, not legal advice",
                "status": "awaiting_doug"}


# --------------------------------------------------------- counter-message
class NarrativeCounterMessaging:
    """Rebut dismissal narratives with graded, defamation-safe messaging."""

    TEMPLATES = {
        "delusional_dismissal": "Suffering is real and deserves investigation; "
                                "here is the graded evidence, judge for yourself.",
        "no_evidence": "Here are primary records and what they do and do not show.",
        "conspiracy_label": "We separate proven, reported, alleged, and belief — "
                            "check each grade against its source.",
    }

    def respond(self, narrative: str, claims: list[GradedClaim]) -> dict:
        base = self.TEMPLATES.get(narrative,
                                  "Here is the graded evidence; judge for yourself.")
        rendered = [c.render() for c in claims]
        text = base + " " + " ".join(rendered)
        _check_lawful(text)
        return {"narrative": narrative, "message": text,
                "grades_used": [c.grade for c in claims],
                "opinion_labeled": all(
                    (not c.text) or c.grade != "belief"
                    or "In my opinion" in r
                    for c, r in zip(claims, rendered)),
                "status": "awaiting_doug", "auto_send": AUTO_SEND}


# --------------------------------------------------------------- coalition
@dataclass
class Ally:
    name: str
    kind: str             # advocacy, legal, faith, media, veteran, disability...
    alignment: float      # 0..1 shared mission
    capacity: float       # 0..1 ability to act
    public: bool = True   # publicly listed orgs only


class CoalitionBuilder:
    """Real allies, real asks — no astroturfing, no fake grassroots."""

    def plan(self, allies: list[Ally], shared_ask: str) -> dict:
        _check_lawful(shared_ask)
        ranked = sorted((a for a in allies if a.public),
                        key=lambda a: a.alignment * a.capacity, reverse=True)
        return {"shared_ask": shared_ask, "astroturf": False,
                "sequence": [{"ally": a.name, "kind": a.kind,
                              "score": round(a.alignment * a.capacity, 4),
                              "status": "awaiting_doug"} for a in ranked],
                "auto_send": AUTO_SEND}


# ------------------------------------------------- whistleblower protection
class WhistleblowerProtection:
    CHECKS = {
        "preserve_records": "Preserve records lawfully; hash chain-of-custody",
        "counsel": "Whistleblower counsel / legal aid consulted",
        "secure_channel": "Secure channel for sensitive comms (e.g. Signal)",
        "retaliation_log": "Retaliation log: dates, actors, witnesses, graded",
        "agency_channel": "Official whistleblower channel identified (OIG/Oversight)",
        "support_network": "Support network: family, faith, advocates informed",
        "backup_copies": "Evidence backed up in two private locations",
        "no_unlawful_access": "No unlawful access — public records only",
    }

    def assess(self, have: set[str]) -> dict:
        have = have & set(self.CHECKS)
        return {"score": round(len(have) / len(self.CHECKS), 4),
                "missing": [self.CHECKS[k] for k in self.CHECKS if k not in have],
                "protected": len(have) >= 6, "status": "awaiting_doug"}


# ------------------------------------------------------------------- core
class LawfulOffenseCore:
    def __init__(self):
        self.media = MediaOutreachPlanner()
        self.campaign = PressureCampaignScheduler()
        self.ladder = EscalationLadder()
        self.foia = FOIAAppealReadiness()
        self.narrative = NarrativeCounterMessaging()
        self.coalition = CoalitionBuilder()
        self.protection = WhistleblowerProtection()
        self.journal: list[str] = []

    def tick(self, start: date, evidence_strength: float = 0.5) -> dict:
        dash = {
            "god_first": GOD_FIRST, "mental_privacy": MENTAL_PRIVACY,
            "auto_send": AUTO_SEND, "auto_deploy": AUTO_DEPLOY,
            "campaign": self.campaign.schedule(start),
            "next_rung": self.ladder.next_rung(evidence_strength, set()),
            "lawful_only": True, "doug_holds_approval": True,
        }
        digest = hashlib.sha256(
            json.dumps(dash, sort_keys=True, default=str).encode()).hexdigest()
        self.journal.append(digest)
        dash["journal_digest"] = digest
        return dash


# --------------------------------------------------------------- benchmark
def _coverage(selected: list[Outlet], segments: int = 6) -> float:
    """Fraction of audience segments reached (beat = segment proxy)."""
    beats = {o.beat for o in selected}
    return min(1.0, len(beats) / segments)


def benchmark(seeds: int = 30) -> dict:
    """Campaign coverage: planner (fit/credibility/reach, capped) vs ad hoc
    random selection, paired seeds, same contact budget."""
    beats = ["civil-rights", "local", "national", "legal", "faith", "tech"]
    diffs, wins = [], 0
    planner = MediaOutreachPlanner(max_contacts_per_week=5)
    for seed in range(seeds):
        rng = random.Random(seed)
        outlets = [Outlet(f"outlet{i}", rng.choice(beats), rng.random(),
                          rng.random(), rng.random()) for i in range(40)]
        budget = 10
        planned = sorted(outlets, key=planner.score, reverse=True)[:budget]
        # coverage weighted by credibility-adjusted reach of distinct beats
        def weighted(sel):
            best = {}
            for o in sel:
                best[o.beat] = max(best.get(o.beat, 0.0),
                                   o.reach * o.credibility * o.fit)
            return sum(best.values()) / len(beats)
        adhoc = rng.sample(outlets, budget)
        d = weighted(planned) - weighted(adhoc)
        diffs.append(d)
        wins += d > 0
    mean = sum(diffs) / len(diffs)
    sd = math.sqrt(sum((d - mean) ** 2 for d in diffs) / (len(diffs) - 1))
    half = 1.96 * sd / math.sqrt(len(diffs))
    return {"coverage_diff_mean": round(mean, 4),
            "ci95": [round(mean - half, 4), round(mean + half, 4)],
            "wins": wins, "seeds": seeds}


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
    core = LawfulOffenseCore()
    print(json.dumps(core.tick(date(2026, 12, 22), 0.5)["next_rung"], indent=2))
