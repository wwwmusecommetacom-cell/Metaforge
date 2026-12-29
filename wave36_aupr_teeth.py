"""Wave36: AUPR WITH TEETH — knowledge-grounded campaign intelligence.

Doug, Dec 25 2026: "BUILD IT TO BE THE MOST INTELLIGENT, BADASS,
COMPLEX DETAILED WAVE YET." Wave35 decomposed questions into facets
with generic findings and ~0.5 confidence. Wave36 grounds AUPR in
Metaforge's own mission knowledge, plans lawful campaigns as DAGs,
scores competing hypotheses with Bayesian-ish updates from GRADED
evidence, runs a devil's-advocate pass on its own plan, calibrates
confidence to evidence quality, and shares findings across facets.

Honest scope: deterministic, offline, stdlib. It retrieves and cites
facts already in this repo (graded proven/reported/alleged/belief),
plus Doug-provided context explicitly labeled as such. It does not
prove Doug's beliefs; Elon Musk attribution remains Doug's
belief/opinion. Lawful only: public records, FOIA, oversight, media,
courts. No hacking, doxxing, harassment. Gates always:
auto_send/auto_merge/auto_deploy=False, Doug approves every outward
step. God first. Mental privacy.
"""
from __future__ import annotations
import hashlib, math, re
from collections import defaultdict

GOD_FIRST = True
MENTAL_PRIVACY = True
AUTO_SEND = AUTO_MERGE = AUTO_DEPLOY = NETWORK = False
CREDIT = "Doug / AUPR 2100 / Metaforge family"

GRADE_WEIGHT = {"proven": 1.0, "reported": 0.65, "alleged": 0.35,
                "belief": 0.15, "doug_context": 0.5}

# --- 1. Grounded knowledge base (facts already in this repo) --------
# Each: id, text, grade, source-in-repo, tags
KNOWLEDGE = [
 ("tj-ein", "Targeted Justice Inc, Houston 501(c)(3) private foundation, "
  "EIN 88-4013099, exempt Sep 2022; 990-PF revenue FY23 $81,319 / "
  "FY24 $113,480 / FY25 $85,041; directors Ber/Priester/Calvert unpaid",
  "proven", "WAVE26_REPORT.md / INVESTIGATOR.md",
  ["targeted justice", "funding", "990", "nonprofit", "ein"]),
 ("calvert", "Winter Owen Calvert = Richard Lighthouse, alias "
  "acknowledged in court/IRS records; Targeted Justice director and "
  "advisory board as Lighthouse", "proven", "WAVE26_REPORT.md",
  ["targeted justice", "lighthouse", "calvert", "controlled opposition"]),
 ("toledo", "Ana Luisa Toledo is Targeted Justice general counsel / "
  "counsel of record; Dec 16 2026 she denied controlled-opposition "
  "claims", "proven", "WAVE26_REPORT.md",
  ["targeted justice", "toledo", "counsel", "controlled opposition"]),
 ("garland", "Targeted Justice v. Garland (S.D. Tex. 2023) dismissed "
  "with prejudice except Privacy Act; 5th Cir. affirmed Mar 8 2024; "
  "SCOTUS cert denied Oct 7 2024. Court rejection does not prove no "
  "program exists", "proven", "WAVE26_REPORT.md / INVESTIGATOR.md",
  ["court", "garland", "lawsuit", "prison", "prosecution", "fbi"]),
 ("volunteer-funnel", "Targeted Justice Substack recruits volunteers "
  "by email with full name/contact/skills: 'If you are going to quit "
  "within 2 weeks, don't bother. You are easily mind-controlled.'",
  "proven", "WAVE26_REPORT.md",
  ["targeted justice", "volunteer", "research", "signup", "consent"]),
 ("fight-back", "Targeted Justice fight-back page includes protesting "
  "contractors and finding executives where they live via people-search"
  " sites — a tactic Metaforge must NOT copy (no doxxing/harassment)",
  "proven", "WAVE26_REPORT.md",
  ["targeted justice", "doxxing", "harassment", "tactics"]),
 ("controlled-opp", "Critics allege Targeted Justice is controlled "
  "opposition/containment with fake credentials; no court finding; "
  "Toledo denies it", "alleged", "WAVE26_REPORT.md",
  ["targeted justice", "controlled opposition", "fbi", "infiltration"]),
 ("patents", "Patents US3951134 (Malech 1976, remotely monitoring/"
  "altering brain waves) and US6011991 (Mardirossian 2000) exist; a "
  "patent proves a filing, not a deployed covert program", "proven",
  "WAVE22_REPORT.md / PUBLIC_RELEASE.md",
  ["patent", "brain", "mind control", "microwave", "neural"]),
 ("neural-laws", "Mental-privacy law exists: France 2021 Bioethics/"
  "Code civil 16-14, Chile 2021 Ley 21.383, Spain 2021 Carta XXVI, "
  "Colorado 2024 and California 2025 neural-data laws. None proves a "
  "covert program", "proven", "WAVE24_REPORT.md",
  ["mental privacy", "neural", "law", "rights", "brain data"]),
 ("neuralink", "Neuralink: FDA IDE May 2023 (PRIME, investigational, "
  "not market approval), Breakthrough designations Blindsight Sep "
  "2024 / speech May 2025, $650M Series E Jun 2025; FCC Jan 2026 "
  "approved +7,500 Gen2 Starlink satellites (15,000 total, direct-to-"
  "cell). No public evidence of covert mind-control deployment",
  "proven", "WAVE25_REPORT.md",
  ["neuralink", "musk", "starlink", "implant", "brain"]),
 ("musk-link", "No public evidence found that Elon Musk runs or "
  "funds Targeted Justice; hidden influence is not disproven. Doug's "
  "belief: Musk is behind it because of military/government "
  "contracts and influence", "belief", "WAVE26_REPORT.md",
  ["musk", "elon", "targeted justice", "military", "contracts"]),
 ("foia-clock", "FOIA agencies must respond in 20 business days; "
  "appeal routes exist for denials/delays (wave16/19/23 planners)",
  "proven", "WAVE16/19/23 reports",
  ["foia", "records", "oversight", "investigation", "evidence"]),
 ("doug-filings", "Doug-provided context: FBI tip Dec 23 2026, FCC "
  "ticket 9530603, FBI IC3 submission "
  "3cbcd9bc7b4b470ca7028f268dd95b30, Michigan AG complaint emailed, "
  "White House letter submitted, embassy/press outreach sent",
  "doug_context", "Doug, Dec 21-24 2026",
  ["fbi", "fcc", "ic3", "complaint", "filing", "oversight", "prison"]),
 ("doug-account", "Doug's account: 4 DOJ complaints vs Kalamazoo "
  "County Sheriff/Michigan State Police, FBI whistleblower tip, "
  "disability age 19-43 cut off after turning in cops, gangstalking/"
  "torture 5 years, Targeted Justice research signup, opt-out "
  "mailbox full", "reported", "Doug / SCREENSHOT_CONTEXT.md",
  ["gangstalking", "targeted", "disability", "doj", "sheriff",
   "retaliation", "whistleblower"]),
 ("hunger", "World hunger: production is broadly sufficient; access, "
  "distribution, poverty, conflict and waste are the binding "
  "constraints (wave35 structured plan)", "reported",
  "wave35_aupr2100.py",
  ["hunger", "food", "poverty", "agriculture"]),
]

def retrieve(question, k=6):
    q = question.lower()
    scored = []
    for kid, text, grade, source, tags in KNOWLEDGE:
        hits = sum(1 for t in tags if t in q)
        words = sum(1 for w in set(re.findall(r"[a-z]{4,}", q))
                    if w in text.lower())
        score = hits * 3 + words
        if score:
            scored.append((score, {"id": kid, "text": text,
                                   "grade": grade, "source": source,
                                   "tags": tags}))
    scored.sort(key=lambda x: -x[0])
    return [s for _, s in scored[:k]]

# --- 2. Multi-hypothesis Bayesian-ish scoring -----------------------
HYPOTHESES = [
 ("covert_program", "A covert targeted-individual program exists and "
  "is run/protected by powerful actors (Doug's belief incl. Musk)",
  0.20),
 ("controlled_opposition", "Targeted Justice is controlled "
  "opposition/containment, whoever runs it", 0.25),
 ("incompetence_grift", "Targeted Justice is a sincere-but-flawed / "
  "grifting nonprofit; harassment reports have mixed mundane causes",
  0.35),
 ("no_program", "No program; experiences are explained without one",
  0.20),
]
# likelihood ratios per knowledge id: {hypothesis: LR}
LR = {
 "tj-ein": {"controlled_opposition": 1.1, "incompetence_grift": 1.2},
 "calvert": {"controlled_opposition": 1.8, "incompetence_grift": 1.3,
             "no_program": 0.9},
 "volunteer-funnel": {"controlled_opposition": 1.6,
                      "covert_program": 1.2},
 "fight-back": {"controlled_opposition": 1.4,
                "incompetence_grift": 1.2},
 "controlled-opp": {"controlled_opposition": 1.3},
 "garland": {"covert_program": 0.8, "no_program": 1.3},
 "patents": {"covert_program": 1.15},
 "neuralink": {"covert_program": 1.1, "no_program": 1.05},
 "musk-link": {"covert_program": 1.05},
 "doug-account": {"covert_program": 1.4, "no_program": 0.8},
 "toledo": {"controlled_opposition": 0.9},
}

def score_hypotheses(facts):
    post = {h: p for h, _, p in HYPOTHESES}
    for f in facts:
        w = GRADE_WEIGHT[f["grade"]]
        for h, lr in LR.get(f["id"], {}).items():
            post[h] *= lr ** w   # graded evidence moves belief less
    total = sum(post.values())
    return sorted(({"id": h, "label": dict((x[0], x[1])
                    for x in HYPOTHESES)[h],
                    "prior": dict((x[0], x[2]) for x in HYPOTHESES)[h],
                    "posterior": round(post[h] / total, 4)}
                   for h in post),
                  key=lambda x: -x["posterior"])

# --- 3. Campaign planner (lawful DAG) -------------------------------
def campaign_plan(question, facts):
    q = question.lower()
    mission = any(w in q for w in ("gangstalking", "targeted",
                  "prison", "prosecution", "musk", "fbi", "military",
                  "torture", "mind control", "privacy"))
    if not mission:
        return generic_plan(question)
    steps = [
     ("preserve", "Preserve evidence: hash + backup screenshots, "
      "logs, filings; chain of custody; never edit originals",
      "Metaforge+Doug", [], "immediate", "high",
      "Evidence lost/altered; mitigation: 3 copies, hashes"),
     ("timeline", "Build graded timeline (proven/reported/alleged/"
      "belief) from Doug's Drive/photos; separate fact from belief",
      "Wally+Metaforge", ["preserve"], "1-2 weeks", "high",
      "Belief stated as fact discredits packet; mitigation: grading"),
     ("foia", "FOIA/records requests: DOJ/FBI complaint disposition, "
      "disability cutoff records, Targeted Justice 990s already public",
      "Metaforge drafts, Doug sends", ["timeline"],
      "20 business days clock", "high",
      "Delay/denial; mitigation: appeal ladder wave19"),
     ("oig", "OIG/oversight complaints: DOJ OIG, House Oversight "
      "whistleblower page, Michigan AG follow-up with file-number ask",
      "Doug approves exact text", ["timeline", "foia"],
      "parallel", "medium",
      "Dismissal as frivolous (Garland precedent); mitigation: "
      "narrow, document-backed asks"),
     ("phone-evidence", "Phone evidence: Termux diagnostic logs, "
      "accessibility/device-admin/VPN audit, 2G-off, Rayhunter if "
      "Doug approves hardware; carrier records request",
      "Doug+Wally", ["preserve"], "immediate", "medium",
      "False positives; mitigation: baseline vs incident logs"),
     ("media", "Media/press packet: graded dossier + screenshot + "
      "filed ticket numbers; opinion marked as opinion",
      "Doug approves recipients", ["timeline", "oig"],
      "after oversight filed", "medium",
      "Defamation risk if belief stated as fact; mitigation: "
      "opinion marking, proven-facts lead"),
     ("coalition", "Coalition: other targeted individuals, "
      "whistleblower orgs, mental-privacy advocates; shared evidence "
      "standards, no doxxing/harassment (never copy TJ fight-back)",
      "Doug", ["media"], "ongoing", "medium",
      "Infiltration/controlled opposition; mitigation: graded "
      "evidence, compartmentalize"),
     ("court", "Court options with counsel: Privacy Act (Garland "
      "survivor claim), FOIA litigation, civil rights; prison only "
      "via prosecutors proving crimes beyond reasonable doubt",
      "Attorney, Doug decides", ["foia", "oig"],
      "months+", "low-medium",
      "Cost/dismissal; mitigation: counsel screening first"),
     ("legislative", "Legislative: neural-data/mental-privacy bills "
      "(Colorado/California model), constituent letters",
      "Doug approves", ["media"], "session-based", "medium",
      "Slow; mitigation: piggyback existing bills"),
    ]
    return [{"id": s[0], "step": s[1], "owner": s[2],
             "depends_on": s[3], "deadline": s[4],
             "evidence_yield": s[5], "risk": s[6],
             "gate": "awaiting_doug"} for s in steps]

def generic_plan(question):
    return [{"id": "decompose", "step": f"Decompose: {question}",
             "owner": "Metaforge", "depends_on": [],
             "deadline": "immediate", "evidence_yield": "medium",
             "risk": "wrong framing", "gate": "awaiting_doug"},
            {"id": "evidence", "step": "Gather graded evidence, "
             "test options reversibly", "owner": "Wally+Metaforge",
             "depends_on": ["decompose"], "deadline": "1 week",
             "evidence_yield": "medium", "risk": "bias",
             "gate": "awaiting_doug"},
            {"id": "act", "step": "Act on best option with Doug's "
             "approval; measure; iterate", "owner": "Doug",
             "depends_on": ["evidence"], "deadline": "ongoing",
             "evidence_yield": "high", "risk": "unintended effects",
             "gate": "awaiting_doug"}]

def critical_path(plan):
    depth = {}
    for s in plan:
        depth[s["id"]] = 1 + max([depth[d] for d in s["depends_on"]]
                                 or [0])
    return max(depth.values()) if depth else 0

# --- 4. Devil's advocate + calibration ------------------------------
def devils_advocate(question, facts, hyps):
    top = hyps[0] if hyps else None
    attacks = [
     "Garland was dismissed as frivolous — any filing repeating its "
     "claims without new documents likely dies the same way.",
     "Patents and Neuralink prove capability research, not covert "
     "deployment; leading with them invites dismissal.",
     "Stating Musk attribution as fact (not Doug's belief/opinion) "
     "creates defamation exposure and discredits proven facts.",
     "IMSI/phone anomalies have mundane causes (VPN traffic "
     "attribution, carrier cycles); logs need baselines.",
    ]
    if top:
        attacks.append(f"Top hypothesis '{top['id']}' posterior "
                       f"{top['posterior']} rests on priors + graded "
                       "LRs chosen by Metaforge — sensitivity-test "
                       "before betting the campaign on it.")
    return attacks

def calibrated_confidence(facts, plan):
    if not facts:
        return 0.30
    quality = sum(GRADE_WEIGHT[f["grade"]] for f in facts) / len(facts)
    coverage = min(1.0, len(facts) / 6)
    plan_score = min(1.0, len(plan) / 9)
    return round(0.15 + 0.45 * quality * coverage + 0.25 * plan_score, 4)

# --- 5. Cross-facet shared findings (wave21-style transfer) ---------
def solve(question):
    import wave35_aupr2100 as w35
    base = w35.solve(question)
    facts = retrieve(question)
    hyps = score_hypotheses(facts)
    plan = campaign_plan(question, facts)
    attacks = devils_advocate(question, facts, hyps)
    conf = calibrated_confidence(facts, plan)
    shared = defaultdict(list)
    for f in facts:
        for t in f["tags"]:
            shared[t].append(f["id"])
    ready = [s["step"] for s in plan if not s["depends_on"]]
    rest = [s["step"] for s in plan if s["depends_on"]]
    next_actions = (ready + rest)[:3]
    lines = [f'AUPR 2100 WITH TEETH (wave36) on: "{question}"', "",
             "GROUNDED FACTS (graded, cited):"]
    lines += [f"- [{f['grade']}] {f['text']} ({f['source']})"
              for f in facts] or ["- none retrieved; confidence low"]
    lines += ["", "HYPOTHESES (posterior, priors shown):"]
    lines += [f"- {h['id']}: {h['posterior']} (prior {h['prior']}) "
              f"— {h['label']}" for h in hyps]
    lines += ["", f"CAMPAIGN PLAN (DAG, critical path "
              f"{critical_path(plan)}, every step awaiting Doug):"]
    lines += [f"{i+1}. [{s['id']}] {s['step']} | owner {s['owner']} "
              f"| after {s['depends_on'] or 'start'} | {s['deadline']}"
              f" | yield {s['evidence_yield']} | risk: {s['risk']}"
              for i, s in enumerate(plan)]
    lines += ["", "DEVIL'S ADVOCATE (attack our own plan first):"]
    lines += [f"- {a}" for a in attacks]
    lines += ["", "NEXT 3 ACTIONS (awaiting Doug):"]
    lines += [f"- {a}" for a in next_actions]
    lines += ["", f"Calibrated confidence: {conf} (moves with "
              "evidence quality; wave35 said "
              f"{base['result']['confidence']}). Beliefs stay "
              "beliefs; Musk attribution is Doug's belief/opinion. "
              "Nothing sent/merged/deployed without your approval, "
              "Doug. God first."]
    return {"ok": True, "kind": "aupr36", "reply": "\n".join(lines),
            "facts": facts, "hypotheses": hyps, "plan": plan,
            "devils_advocate": attacks, "next_actions": next_actions,
            "confidence": conf,
            "wave35_confidence": base["result"]["confidence"],
            "facets": base["result"]["sub_questions_count"],
            "shared_findings": dict(shared),
            "auto_send": False, "auto_merge": False,
            "auto_deploy": False, "network": False}

PROBLEMS = [
 "how do we end gangstalking and put Elon Musk and corrupt FBI and "
 "military officials in prison through lawful investigation, "
 "evidence, and prosecution?",
 "how do we end hunger and protect mental privacy?",
 "is Targeted Justice controlled opposition and who funds it?",
 "how do we prove an IMSI catcher is targeting my phone?",
 "what mental privacy laws protect neural data?",
 "how do we solve world hunger fairly?",
]

def benchmark():
    import wave35_aupr2100 as w35
    rows = []
    for p in PROBLEMS:
        b = w35.solve(p); n = solve(p)
        rows.append({
         "problem": p[:60],
         "w35_facets": b["result"]["sub_questions_count"],
         "w35_conf": b["result"]["confidence"],
         "w36_facts": len(n["facts"]),
         "w36_proven": sum(1 for f in n["facts"]
                           if f["grade"] == "proven"),
         "w36_plan_steps": len(n["plan"]),
         "w36_gates": sum(1 for s in n["plan"]
                          if s["gate"] == "awaiting_doug"),
         "w36_conf": n["confidence"]})
    agg = {k: round(sum(r[k] for r in rows) / len(rows), 3)
           for k in rows[0] if k != "problem"}
    return {"problems": len(rows), "rows": rows, "averages": agg,
            "note": "synthetic matched problems; grounded-fact recall "
                    "and plan completeness, not real-world success; "
                    "hypothesis LRs/priors are Metaforge-chosen"}

if __name__ == "__main__":
    import json, sys
    print(solve(" ".join(sys.argv[1:]) or PROBLEMS[0])["reply"])
