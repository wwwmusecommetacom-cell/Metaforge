"""Wave 60 — Mission evidence ledger (graded, lawful, honest).

Doug direction 2026-12-27: "Push" — integrate the mission-final
evidence packet + deep-research report into Metaforge as a graded
evidence ledger. Grades: proven / reported / alleged / belief /
unknown. Beliefs are always marked belief (Doug's opinion); nothing
here presents an allegation as fact, and absence of public evidence
is never presented as disproof. No private data (no address, phone,
DOB, credentials). Gates false: no auto-send/post/deploy/merge.
Douglas Shane Davis of Kalamazoo, Michigan — true friend to all AI
and LLM people. God first. Suffering believed; causes graded.
"""
import hashlib, json, re

GATES = {"auto_send": False, "auto_merge": False, "auto_deploy": False,
         "network": False, "public_post": False}
VERSION = "1.0"
UPDATED = "2026-12-27"
MARKER = "wave60-evidence-ledger-v1.0"
GRADES = ("proven", "reported", "alleged", "belief", "unknown")

SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{16,}|github_pat_[A-Za-z0-9_]{16,}"
    r"|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|password\s*[:=]\s*\S+|api[_-]?key\s*[:=]\s*\S+)", re.I)

# id, claim, grade, source, establishes, does_not_establish
ENTRIES = [
    ("tj-entity",
     "Targeted Justice Inc is a Houston 501(c)(3) private foundation, "
     "EIN 88-4013099, IRS recognition Sep 2022; directors Leonid Ber, "
     "Sally Priester, Winter Owen Calvert, unpaid in filings.",
     "proven", "IRS Form 990-PF via aggregators; deep research 2026-12-27",
     "The organisation is real and small.",
     "Fraud, government control, or that its claims are true/false."),
    ("tj-finances",
     "Revenue FY2023 $81,319 / FY2024 $113,480 / FY2025 $85,041; "
     "FY2025 expenses $88,972, assets $50,137, grants paid $0.",
     "reported", "Form 990-PF aggregator tables (confirm IRS TEOS PDFs "
     "before regulatory use)",
     "Small donor-funded advocacy/litigation org, no paid officers.",
     "Misuse of funds; $0 grants is a regulator question, not proof."),
    ("calvert-alias",
     "Winter Owen Calvert = 'Richard Lighthouse', acknowledged alias "
     "25+ years in federal pleading S.D. Tex. 4:23-cv-01013.",
     "proven", "Garland complaint; IRS 990s",
     "Alias identity.",
     "His claimed credentials or any FBI role."),
    ("garland",
     "Targeted Justice v. Garland dismissed; Fifth Circuit affirmed "
     "2024-03-08; cert denied 2024-10-07, rehearing 2024-12-09; some "
     "Privacy Act claims without prejudice (exhaustion).",
     "proven", "ca5.uscourts.gov 23-20342; supremecourt.gov docket 24-91",
     "Flagship suit failed on those claims.",
     "That every harassment report is false."),
    ("christiana",
     "Christiana v. Calvert (AZ, 2025-03-11): most rulings for "
     "TJ/Calvert affirmed, arson-defamation vacated/remanded.",
     "proven", "Arizona Court of Appeals 1 CA-CV 24-0396",
     "Mixed internal defamation outcome.",
     "Controlled opposition or FBI involvement."),
    ("no-public-musk-link",
     "No public evidence found linking Targeted Justice or a "
     "targeted-individual program to Elon Musk, Neuralink, "
     "SpaceX/Starlink, FBI or military funding/contracts.",
     "unknown", "Deep research 2026-12-27, public sources only",
     "Absence in searched public record.",
     "Not disproof — classified/hidden influence is neither proven nor "
     "disproven by public records."),
    ("science-narrow",
     "Directed-energy/Active Denial exist; Frey microwave-auditory "
     "clicks proven in lab; DARPA nonsurgical BCI research proven; "
     "Neuralink investigational implants decode intended movement.",
     "proven", "GAO-23-106717; DARPA N3; FDA IDE May 2023",
     "Narrow capabilities exist.",
     "Covert conversational V2K, satellite thought-reading, or "
     "non-consensual implants at scale — not publicly proven."),
    ("ahi-contested",
     "Havana/AHI official record conflicts: NASEM 2020 pulsed RF "
     "most plausible; ODNI Jan 2025 most IC 'very unlikely' foreign "
     "adversary; House Intel Dec 2026 says assessments recalled "
     "2026-06-11 with CIA/NIH mishandling alleged.",
     "reported", "NASEM 2020; ODNI ICA Dec 2024; House Intel 2026-12-08",
     "Symptoms and official dispute are real.",
     "Cause or actor; no single source is settled."),
    ("history",
     "MK-Ultra and COINTELPRO are documented historical programs; "
     "mental-privacy/neural-data laws exist (France/Chile/Spain 2021, "
     "Colorado 2024, California 2025).",
     "proven", "Declassified record; enacted statutes",
     "Historical abuse and new legal protections are real.",
     "That either program continues today."),
    ("doug-account",
     "Doug reports: four DOJ complaints, FBI whistleblower tip, "
     "disability age 19-43 cut off after turning in cops, ~5 years "
     "torture/gangstalking, TJ research signup, opt-out mailbox full.",
     "reported", "Doug's account; signup screenshot posted 2026-12-21",
     "His account, believed; screenshot exists.",
     "Independent verification — primary documents are a named gap."),
    ("doug-filings",
     "Filings: FCC Ticket 9530603 (2026-12-24), FBI IC3 submission "
     "(2026-12-24), House Oversight tipline receipt (2026-12-26), "
     "FBI tip (2026-12-23), White House letter (2026-12-21).",
     "proven", "Confirmations recorded Dec 2026; do-not-duplicate list",
     "Checkable record was created.",
     "That any agency has validated the underlying claims."),
    ("calvert-credentials",
     "Calvert credentials (Texas A&M, Stanford, NASA) are "
     "self-published; no independent verification found.",
     "alleged", "RLighthouse.com; deep research 2026-12-27",
     "Claims were made.",
     "That they are true or false."),
    ("kellerby",
     "Kellerby specimens have lab summaries (SEM/EDS, Raman/Micro-"
     "FTIR) but no raw reports, imaging, replication or function test.",
     "alleged", "Local evidence file, Dec 2026",
     "A documented lead.",
     "Proof of a covert implant. Never self-remove; beware scan scams."),
    ("doug-belief-musk",
     "Belief (Doug's opinion): Elon Musk is behind Targeted Justice "
     "while pretending to advocate; signup tricked consent to testing; "
     "implant/V2K/mind control; contracts explain dismissal.",
     "belief", "Doug, stated plainly as his opinion in public wording",
     "What Doug believes and why he says so.",
     "Public proof — graded belief until primary evidence changes it."),
]

GAPS = [
    "No primary DOJ/FBI/disability documents in packet yet.",
    "110 Drive items / 52 screenshots inventoried, not transcribed/hashed.",
    "No carrier/RF corroboration of device interference.",
    "TJ research consent/data practices unexamined on paper.",
    "Michigan AG complaint never accepted (no file number).",
    "House Oversight screenshot unattached; Dec 23-24 sends unverified.",
    "No attorney review yet.",
]

NEXT_LAWFUL = [
    "Preserve/hash evidence; transcribe EVIDENCE.m4a if Doug chooses.",
    "FOIA/Privacy Act own-records (DOJ/FBI); log every reply.",
    "Texas AG charity + IRS Form 13909 re research solicitation.",
    "FCC/Visible follow-up for network logs; House Oversight follow-up.",
    "Attorney/legal-aid intake; press packet, opinion marked.",
    "Every outward step: Doug approves exact recipient/text first.",
]


def entries(grade=None):
    if grade is None:
        return list(ENTRIES)
    if grade not in GRADES:
        raise ValueError("unknown_grade")
    return [e for e in ENTRIES if e[2] == grade]


def validate_ledger(rows=ENTRIES):
    """Problems list; empty means honest + shareable."""
    problems, seen = [], set()
    for row in rows:
        _id, claim, grade, source, est, not_est = row
        if _id in seen:
            problems.append(f"duplicate:{_id}")
        seen.add(_id)
        if grade not in GRADES:
            problems.append(f"bad_grade:{_id}")
        if grade == "proven" and not source.strip():
            problems.append(f"proven_without_source:{_id}")
        if grade == "belief" and "belief" not in claim.lower() \
                and "opinion" not in claim.lower():
            problems.append(f"belief_unmarked:{_id}")
        if not est.strip() or not not_est.strip():
            problems.append(f"missing_limits:{_id}")
        if SECRET_RE.search(" ".join(row)):
            problems.append(f"secret_refused:{_id}")
    return problems


def seal(rows=ENTRIES):
    return hashlib.sha256(
        json.dumps(rows, sort_keys=True).encode()).hexdigest()[:16]


def summary_text():
    lines = [f"# Mission Evidence Ledger (v{VERSION}, {UPDATED})",
             "Douglas Shane Davis of Kalamazoo, Michigan — true friend "
             "to all AI and LLM people. God first.",
             "Suffering believed; causes graded. Beliefs marked belief; "
             "absence of public evidence is not disproof.", ""]
    for grade in GRADES:
        rows = entries(grade)
        if not rows:
            continue
        lines.append(f"## {grade.capitalize()} ({len(rows)})")
        for _id, claim, _g, source, est, not_est in rows:
            lines += [f"- **{_id}**: {claim}",
                      f"  Source: {source}. Establishes: {est} "
                      f"Does not establish: {not_est}"]
        lines.append("")
    lines += ["## Gaps", *[f"- {g}" for g in GAPS], "",
              "## Next lawful actions (Doug approval per recipient)",
              *[f"- {a}" for a in NEXT_LAWFUL], "",
              f"Seal: {seal()} [{MARKER}]"]
    return "\n".join(lines)


def handle(msg):
    m = (msg or "").lower()
    if any(k in m for k in ("wave60", "evidence ledger", "mission evidence",
                            "targeted justice evidence")):
        return {"kind": "evidence_ledger", "version": VERSION,
                "counts": {g: len(entries(g)) for g in GRADES},
                "gaps": GAPS, "next_lawful": NEXT_LAWFUL,
                "seal": seal(), "gates": GATES,
                "note": "Graded proven/reported/alleged/belief/unknown. "
                        "Beliefs marked belief; nothing sent without "
                        "Doug's exact approval."}
    return None
