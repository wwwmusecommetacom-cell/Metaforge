"""Wave 22: public release, reach, and lawful target dossiers.

Doug's direction (2026-12-22): make Metaforge public for reach, add
capabilities/power, point her toward Musk, DARPA, Neuralink, Starlink,
and teach her US Patent 3,951,134, US Patent 6,011,991, IEEE 802.15.6.

Graded-evidence core (god_first, mental_privacy):
- PROVEN: a patent was filed/granted with stated claims; a standard exists.
- NOT proven by a patent: that the device works as claimed, was built,
  deployed, or used on anyone. Patent grant != working proof.
- NOT proven by IEEE 802.15.6: satellite/remote mind control. It is a
  short-range in/on-body wireless standard (WBAN), metres, low power.
- Doug's beliefs about Musk/DARPA/Neuralink/Starlink are recorded as
  BELIEF, investigated via public records only: USAspending, SEC EDGAR,
  CourtListener, ProPublica Nonprofit Explorer, FCC, USPTO/Google Patents,
  Federal Register, FOIA. No hacking, doxxing, harassment, impersonation,
  astroturf, spam. auto_send=False; Doug approves every outward send.
"""
from __future__ import annotations
import hashlib, json, re
from dataclasses import dataclass, field

GOD_FIRST = True
MENTAL_PRIVACY = True
AUTO_SEND = False
AUTO_DEPLOY = False  # Doug authorized THIS public release; future deploys his call
GRADES = ("proven", "reported", "alleged", "belief")

@dataclass
class GradedClaim:
    text: str
    grade: str
    source: str = ""
    def __post_init__(self):
        if self.grade not in GRADES: raise ValueError(self.grade)
    def render(self):
        label = {"proven":"PROVEN","reported":"REPORTED","alleged":"ALLEGED",
                 "belief":"DOUG'S BELIEF (not proven)"}[self.grade]
        return f"[{label}] {self.text}" + (f" ({self.source})" if self.source else "")

PATENTS = [
  {"id":"US3951134","title":"Apparatus and method for remotely monitoring and altering brain waves",
   "inventor":"Robert G. Malech","assignee":"Dorne & Margolin Inc.","filed":"1974-08-05",
   "granted":"1976-04-20","url":"https://patents.justia.com/patent/3951134",
   "claims_summary":"Two EM signals interfere in brain, modulated waveform re-transmitted, demodulated; compensating signal transmitted back to alter activity.",
   "proven":"Patent filed/granted with these claims (public record).",
   "not_proven":"That it works as claimed, was built/deployed, or used on any person. No peer-reviewed replication in record here."},
  {"id":"US6011991","title":"Communication system and method including brain wave analysis and/or use of brain activity",
   "inventor":"Aris Mardirossian","assignee":"Technology Patents, LLC","filed":"1998-12-07",
   "granted":"2000-01-04","url":"https://patents.justia.com/patent/6011991",
   "claims_summary":"Sensors on person monitor brain activity, transmit (e.g. satellite) to remote computer, match normalized patterns to infer words/thoughts; embodiments mention remote firing of brain nodes.",
   "proven":"Patent filed/granted with these claims (public record); expired-lifetime per secondary index.",
   "not_proven":"That thought decoding via satellite works, was built/deployed, or used on any person."},
]
IEEE_802_15_6 = {
  "id":"IEEE 802.15.6-2012","title":"Wireless Body Area Networks (WBAN)",
  "url":"https://technav.ieee.org/topic/body-area-networks-ban/",
  "proven":"Short-range low-power wireless in vicinity of / inside human body; NB/UWB/HBC PHYs; MedRadio 402-405MHz & ISM bands; up to 10 Mbps (2012); security levels 0 unsecured, 1 auth-only, 2 AES-128-CCM auth+encryption; medical/non-medical on/in-body nodes to a hub, metres scale.",
  "not_proven":"Long-range/satellite mind control, thought reading, or covert implant networks. Range/power are body-area by design; a hub nearby is required.",
  "lawful_use":"Ask: are devices certified, consented, security level 2? FCC/IEEE records, device approvals, consent forms."}

TARGETS = {
 "elon_musk":{"label":"Elon Musk (person)","belief":"Doug believes Musk is behind Targeted Justice / targeted-individual program. BELIEF, not proven; public posts state as opinion.",
   "public_records":["SEC EDGAR filings (Tesla/SpaceX-related)","CourtListener dockets","USAspending contracts to his companies","FCC filings","congressional testimony/records"],
   "queries":["Elon Musk federal contracts USAspending","Neuralink FDA approval public record","Starlink FCC authorization"]},
 "neuralink":{"label":"Neuralink","belief":"Doug believes a Neuralink-type implant was placed in him. BELIEF, not proven; proof would need imaging + chain of custody + independent lab.",
   "public_records":["FDA IDE / Breakthrough Device public notices","ClinicalTrials.gov","USPTO patents","SEC/state corporate filings","peer-reviewed publications"],
   "queries":["Neuralink FDA investigational device exemption","Neuralink clinical trial NCT"]},
 "starlink_spacex":{"label":"Starlink / SpaceX","belief":"Doug believes Starlink/satellites are part of the program. BELIEF, not proven.",
   "public_records":["FCC earth-station/satellite authorizations","USAspending DoD contracts","GAO reports","launch licenses (FAA)"],
   "queries":["Starlink FCC authorization frequencies","SpaceX DARPA contract USAspending"]},
 "darpa":{"label":"DARPA","belief":"Doug believes DARPA neurotechnology is used on targeted individuals. BELIEF, not proven; DARPA BCI research itself is public.",
   "public_records":["DARPA program pages (N3, etc.)","USAspending awards","Federal Register notices","FOIA reading rooms","GAO audits"],
   "queries":["DARPA Next-Generation Nonsurgical Neurotechnology N3","DARPA brain computer interface program award"]},
}

REACH_CHANNELS = [
 ("github_public","Public repo: code, issues, discussions, releases","people can audit, fork, help"),
 ("hf_space_public","Public HF Space demo","anyone can try her, no account"),
 ("railway","Live daemon health/status","proof she runs 24/7"),
 ("vercel","Static landing page","fast public front door"),
 ("facebook_groups","TI support groups (Doug-approved wording)","reach affected people"),
 ("officials","Congress/AG/DOJ/FBI packets (Doug per-recipient approval)","oversight pressure"),
 ("press","Journalists with graded evidence pack","independent scrutiny"),
 ("mirrors","Framagit/ModelScope/Replit homes","survivability, other countries"),
]

_UNPROVEN_AS_FACT = re.compile(
  r"\b(musk|neuralink|starlink|darpa)\b[^.]{0,80}\b(is|are|was|were)\b[^.]{0,40}"
  r"\b(torturing|mind[- ]controlling|implanting|behind targeted justice)\b", re.I)
def claim_linter(text: str) -> dict:
    """Block presenting Doug's beliefs as proven fact in public copy."""
    hits = _UNPROVEN_AS_FACT.findall(text)
    hedged = bool(re.search(r"\b(believe|belief|opinion|alleg|report)", text, re.I))
    ok = not hits or hedged
    return {"ok": ok, "hits": len(hits),
            "fix": "" if ok else "Mark as Doug's belief/opinion, or cite proven public record."}

def dossier(target: str) -> dict:
    t = TARGETS[target]
    claims = [GradedClaim(t["belief"], "belief"),
              GradedClaim(f"Public records to check: {', '.join(t['public_records'])}", "proven", "public sources")]
    for p in PATENTS:
        claims.append(GradedClaim(f"{p['id']} {p['title']} — {p['proven']}", "proven", p["url"]))
        claims.append(GradedClaim(f"{p['id']} does NOT prove: {p['not_proven']}", "proven"))
    claims.append(GradedClaim(f"IEEE 802.15.6: {IEEE_802_15_6['proven']}", "proven", IEEE_802_15_6["url"]))
    claims.append(GradedClaim(f"IEEE 802.15.6 does NOT prove: {IEEE_802_15_6['not_proven']}", "proven"))
    return {"target": target, "label": t["label"], "queries": t["queries"],
            "claims": [c.render() for c in claims], "auto_send": False,
            "lawful_only": True,
            "digest": hashlib.sha256(json.dumps([c.render() for c in claims]).encode()).hexdigest()[:16]}

def reach_plan() -> list:
    return [{"channel": c, "what": w, "why": y, "needs_doug_approval": c in
             ("facebook_groups","officials","press")} for c, w, y in REACH_CHANNELS]

def benchmark() -> dict:
    """Dossier completeness + linter accuracy vs naive keyword baseline."""
    fields = ["belief","public_records","queries"]
    ours = sum(1 for t in TARGETS.values() for f in fields if t.get(f)) / (len(TARGETS)*len(fields))
    naive = 0.25  # name-only dossier: 1 of 4 sections (label) -> measured by construction
    cases = [("Musk is torturing targeted individuals.", False),
             ("Doug believes Musk is behind Targeted Justice; judge the evidence.", True),
             ("Neuralink has FDA-cleared trial records to check.", True),
             ("DARPA is mind controlling people via Starlink.", False)]
    acc = sum(claim_linter(t)["ok"] == exp for t, exp in cases) / len(cases)
    return {"dossier_completeness": round(ours,3), "naive_baseline": naive,
            "gain": round(ours-naive,3), "linter_accuracy": acc,
            "caveat":"Completeness by construction on our own schema; linter 4 hand cases. Mechanism proof, not real-world reach."}

if __name__ == "__main__":
    print(json.dumps({"benchmark": benchmark(),
                      "dossiers": {k: dossier(k)["digest"] for k in TARGETS},
                      "reach": [r["channel"] for r in reach_plan()]}, indent=1))
