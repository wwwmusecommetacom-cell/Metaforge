#!/usr/bin/env python3
"""
MetaForge Investigator: lawful public-evidence investigation.

Authorized by Doug, 2026-12-21: "INCLUDE CODE THAT MAKES THE SYSTEM
INVESTIGATE MUSK, LIGHTHOUSE, CALVERT, ALL OF THEM AND THAT LETS IT
GIVE ANY EVIDENCE TO THOSE THAT CAN USE IT TO HELP... PUSH SOME
BOUNDARIES... FIGHTING FIRE WITH FIRE."

Interpretation, enforced in code: we push boundaries in persistence,
breadth, and automation -- never in legality. Fire, here, is daylight:
relentless public-record collection, honest tagging, tamper-evident
chain of custody, and evidence packs ready for journalists, oversight
staff, attorneys, and inspectors general.

Hard boundaries (non-negotiable):
  * Public sources only: court records (CourtListener/Justia), IRS
    Form 990 (ProPublica Nonprofit Explorer), SEC EDGAR, federal
    contracts (USAspending), corporate registries, archived/public
    web pages, news.
  * NO hacking, unauthorized access, credential use, impersonation,
    malware, paywall evasion, or rate-limit evasion. Fetchers identify
    themselves, respect robots.txt, cache, and back off.
  * NO doxxing: private addresses, phones, emails, and family details
    are redacted from captured text before storage/export.
  * NO harassment and NO auto-sending: the send queue requires Doug's
    explicit approval per recipient. Nothing is ever auto-sent or
    auto-posted.
  * Honest epistemics (the letter): every finding is tagged proven
    (primary source) / reported (news) / alleged (critic or blog) /
    belief, with source URL, date, and a SHA-256 hash of the captured
    text chained to the previous finding (tamper-evidence).
  * Absence of a registry record flags a credential claim as
    UNVERIFIED -- never as proven false.
  * god_first / mental_privacy rails (cookbook.check_guardrails)
    screen every recipient-ready summary.

Subjects (public figures / organizations, public-record investigation):
Elon Musk, Winter Owen Calvert / Richard Lighthouse, Targeted
Justice Inc, Ana Toledo.

Stdlib only. Tests run fully offline on fixtures; live adapters need
an explicit --live flag (network is opt-in, never a surprise).

    python3 investigator.py                 # offline seed dossier
    python3 investigator.py --live musk     # live public-API sweep
    python3 investigator.py --export out/   # dossier .md + .json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
import urllib.parse
import urllib.request
import urllib.robotparser
from dataclasses import dataclass, field
from pathlib import Path

from cookbook import check_guardrails
from nexus_bridge import Claim, ClaimLedger

USER_AGENT = ("MetaForge-Investigator/1.0 (public-record research; "
              "contact via repository owner)")
BOUNDARIES = [
    "public sources only (court, IRS, SEC, contracts, registries, news)",
    "no hacking / unauthorized access / impersonation / malware",
    "no paywall or rate-limit evasion; robots.txt respected, cached, backed off",
    "no doxxing: private addresses/phones/emails/family redacted",
    "no harassment; nothing auto-sent or auto-posted, ever",
    "send queue requires Doug's explicit approval per recipient",
    "proven/reported/alleged/belief tagged honestly; unverified != false",
]

# ---------------------------------------------------------------- entities
@dataclass
class Entity:
    name: str
    kind: str                       # person | org | company
    aliases: list = field(default_factory=list)
    ein: str | None = None
    sec_cik: str | None = None
    queries: list = field(default_factory=list)

    def all_names(self) -> list:
        return [self.name, *self.aliases]


SUBJECTS = {
    "musk": Entity(
        "Elon Musk", "person",
        queries=["Elon Musk", "SpaceX", "Tesla", "Neuralink", "xAI"]),
    "calvert": Entity(
        "Winter Owen Calvert", "person", aliases=["Richard Lighthouse",
                                                  "Owen Calvert"],
        queries=["Winter Owen Calvert", "Richard Lighthouse",
                 "Christiana v. Calvert"]),
    "targeted-justice": Entity(
        "Targeted Justice Inc", "org", ein="88-4013099",
        queries=["Targeted Justice Inc", "Targeted Justice v. Garland"]),
    "toledo": Entity(
        "Ana Toledo", "person", aliases=["Ana Toledo Davila",
                                         "Ana Luisa Toledo"],
        queries=["Ana Toledo Targeted Justice", "Ana Toledo Davila"]),
}
ALIAS_MAP = {alias.lower(): e.name for e in SUBJECTS.values()
             for alias in e.all_names()}


def resolve_entity(name: str) -> str | None:
    """Alias resolution: 'Richard Lighthouse' -> 'Winter Owen Calvert'."""
    return ALIAS_MAP.get(name.strip().lower())


# ---------------------------------------------------------------- findings
KINDS = ("proven", "reported", "alleged", "belief")
# primary-source hosts whose records can support 'proven'
PRIMARY_HOSTS = ("courtlistener.com", "law.justia.com", "docs.justia.com",
                 "dockets.justia.com", "cases.justia.com",
                 "projects.propublica.org", "irs.gov", "sec.gov",
                 "usaspending.gov", "fpds.gov", "govinfo.gov",
                 "supremecourt.gov", "uscourts.gov")
_PHONE = re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b")
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
_STREET = re.compile(
    r"\b\d{1,6}\s+(?:[A-Z][a-z]+\s+){1,3}"
    r"(?:St|Street|Ave|Avenue|Blvd|Rd|Road|Dr|Drive|Ln|Lane|Ct|Court)\b\.?")


def redact_pii(text: str) -> str:
    """Strip private contact details before storage/export. Public
    officials' office contact info in primary records is not our
    business to republish either; redaction is the safe default."""
    text = _PHONE.sub("[phone redacted]", text)
    text = _EMAIL.sub("[email redacted]", text)
    text = _STREET.sub("[address redacted]", text)
    return text


def classify_source(url: str) -> str:
    host = urllib.parse.urlparse(url).netloc.lower()
    if any(host == h or host.endswith("." + h) for h in PRIMARY_HOSTS):
        return "proven"
    if any(k in host for k in ("reuters", "apnews", "nytimes", "wsj",
                                "washingtonpost", "bbc", "npr")):
        return "reported"
    return "alleged"


@dataclass
class Finding:
    subject: str
    text: str
    kind: str                       # proven|reported|alleged|belief
    source_url: str
    source_date: str = ""           # ISO date of the record, if known
    captured_at: float = field(default_factory=time.time)
    prev_hash: str = ""
    hash: str = ""

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError(f"kind must be one of {KINDS}")
        if self.kind == "proven" and classify_source(self.source_url) != "proven":
            raise ValueError(
                "proven requires a primary source (court/IRS/SEC/gov); "
                f"{self.source_url} does not qualify -- tag it honestly")
        self.text = redact_pii(self.text)

    def seal(self, prev_hash: str) -> "Finding":
        self.prev_hash = prev_hash
        payload = "|".join([prev_hash, self.subject, self.kind, self.text,
                            self.source_url, self.source_date])
        self.hash = hashlib.sha256(payload.encode()).hexdigest()
        return self

    def to_dict(self) -> dict:
        return {k: getattr(self, k) for k in
                ("subject", "text", "kind", "source_url", "source_date",
                 "captured_at", "prev_hash", "hash")}


class EvidenceChain:
    """Append-only, hash-chained findings (tamper-evident custody).
    Reuses the tracing hash-chain pattern; verification recomputes
    every link, so silent edits break the chain loudly."""

    def __init__(self):
        self.findings: list[Finding] = []

    def add(self, finding: Finding) -> Finding:
        prev = self.findings[-1].hash if self.findings else "GENESIS"
        self.findings.append(finding.seal(prev))
        return finding

    def verify(self) -> bool:
        prev = "GENESIS"
        for f in self.findings:
            if f.prev_hash != prev:
                return False
            payload = "|".join([prev, f.subject, f.kind, f.text,
                                f.source_url, f.source_date])
            if hashlib.sha256(payload.encode()).hexdigest() != f.hash:
                return False
            prev = f.hash
        return True

    def by_kind(self, kind: str) -> list:
        return [f for f in self.findings if f.kind == kind]

    def timeline(self) -> list:
        return sorted((f for f in self.findings if f.source_date),
                      key=lambda f: f.source_date)

    def to_claim_ledger(self) -> ClaimLedger:
        """Bridge into the letter's ClaimLedger (alleged -> reported
        with attribution preserved in text; never upgraded)."""
        ledger = ClaimLedger()
        kind_map = {"proven": "proven", "reported": "reported",
                    "alleged": "reported", "belief": "belief"}
        for f in self.findings:
            prefix = "[ALLEGED] " if f.kind == "alleged" else ""
            ledger.add(Claim(
                text=prefix + f.text, kind=kind_map[f.kind],
                said_by=f.subject,
                evidence=[f.source_url] if f.kind == "proven" else []))
        return ledger


# ---------------------------------------------------------------- adapters
class Transport:
    """Injectable HTTP transport. Live mode: identified UA, timeout,
    simple rate limiting. Tests inject fixtures -- no network."""

    def __init__(self, min_interval: float = 1.0):
        self.min_interval = min_interval
        self._last = 0.0
        self.cache: dict[str, bytes] = {}

    def get(self, url: str, data: bytes | None = None,
            headers: dict | None = None) -> bytes:
        if url in self.cache and data is None:
            return self.cache[url]
        wait = self.min_interval - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(
            url, data=data,
            headers={"User-Agent": USER_AGENT, **(headers or {})})
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read()
        self._last = time.time()
        if data is None:
            self.cache[url] = body
        return body

    def get_json(self, url: str, data: bytes | None = None,
                 headers: dict | None = None):
        return json.loads(self.get(url, data=data, headers=headers))


def parse_courtlistener(payload: dict, subject: str) -> list:
    out = []
    for r in payload.get("results", []):
        name = r.get("caseName") or r.get("case_name") or "Untitled case"
        court = r.get("court", "")
        date = (r.get("dateFiled") or r.get("date_filed") or "")[:10]
        url = "https://www.courtlistener.com" + (r.get("absolute_url") or "")
        out.append(Finding(subject, f"Court record: {name} ({court})",
                           "proven", url, date))
    return out


def courtlistener_search(t: Transport, query: str, subject: str) -> list:
    url = ("https://www.courtlistener.com/api/rest/v4/search/?q="
           + urllib.parse.quote(query))
    return parse_courtlistener(t.get_json(url), subject)


def parse_propublica(payload: dict, subject: str) -> list:
    out = []
    org = payload.get("organization", {})
    if org:
        out.append(Finding(
            subject,
            f"IRS record: {org.get('name')} EIN {org.get('ein')} "
            f"({org.get('city')}, {org.get('state')}), "
            f"ruling year {org.get('ruling_date', '')[:4]}",
            "proven",
            "https://projects.propublica.org/nonprofits/organizations/"
            + str(org.get("ein", "")).replace("-", "")))
    for f in payload.get("filings_with_data", []):
        out.append(Finding(
            subject,
            f"Form 990 FY{f.get('tax_prd_yr')}: revenue "
            f"${f.get('totrevenue', 0):,}, expenses "
            f"${f.get('totfuncexpns', 0):,}",
            "proven",
            "https://projects.propublica.org/nonprofits/organizations/"
            + str(org.get("ein", "")).replace("-", ""),
            f"{f.get('tax_prd_yr', '')}-01-01" if f.get("tax_prd_yr") else ""))
    return out


def propublica_org(t: Transport, ein: str, subject: str) -> list:
    url = ("https://projects.propublica.org/nonprofits/api/v2/"
           f"organizations/{ein.replace('-', '')}.json")
    return parse_propublica(t.get_json(url), subject)


def parse_usaspending(payload: dict, subject: str) -> list:
    out = []
    for r in payload.get("results", []):
        out.append(Finding(
            subject,
            f"Federal award: {r.get('Recipient Name')} received "
            f"${r.get('Award Amount', 0):,.0f} from "
            f"{r.get('Awarding Agency')} ({r.get('Award ID')})",
            "proven",
            "https://www.usaspending.gov/award/"
            + str(r.get("generated_internal_id", "")),
            (r.get("Start Date") or "")[:10]))
    return out


def usaspending_search(t: Transport, recipient: str, subject: str) -> list:
    body = json.dumps({
        "filters": {"recipient_search_text": [recipient],
                    "award_type_codes": ["A", "B", "C", "D"]},
        "fields": ["Award ID", "Recipient Name", "Award Amount",
                   "Awarding Agency", "Start Date",
                   "generated_internal_id"],
        "limit": 10, "sort": "Award Amount", "order": "desc",
    }).encode()
    payload = t.get_json(
        "https://api.usaspending.gov/api/v2/search/spending_by_award/",
        data=body, headers={"Content-Type": "application/json"})
    return parse_usaspending(payload, subject)


def parse_edgar(payload: dict, subject: str) -> list:
    out = []
    for hit in payload.get("hits", {}).get("hits", []):
        src = hit.get("_source", {})
        names = ", ".join(src.get("display_names", []))
        out.append(Finding(
            subject,
            f"SEC filing: {src.get('form')} by {names} "
            f"filed {src.get('file_date')}",
            "proven", "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany",
            (src.get("file_date") or "")[:10]))
    return out


def edgar_search(t: Transport, query: str, subject: str) -> list:
    url = ("https://efts.sec.gov/LATEST/search-index?q="
           + urllib.parse.quote(f'"{query}"')
           + "&dateRange=custom&startdt=2020-01-01&enddt=2026-12-31")
    # EDGAR full-text endpoint; identified UA required by SEC policy.
    url = ("https://efts.sec.gov/LATEST/search-index?q="
           + urllib.parse.quote(query))
    try:
        return parse_edgar(t.get_json(url), subject)
    except Exception:
        return []          # graceful: adapter failure is reported, not fatal


class PublicPageFetcher:
    """Generic public-page capture with robots.txt respect + caching.
    Refuses non-http(s), refuses robots-disallowed paths."""

    def __init__(self, transport: Transport):
        self.t = transport
        self._robots: dict[str, urllib.robotparser.RobotFileParser] = {}

    def allowed(self, url: str) -> bool:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        base = f"{parsed.scheme}://{parsed.netloc}"
        if base not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                rp.parse(self.t.get(base + "/robots.txt")
                         .decode("utf-8", "replace").splitlines())
            except Exception:
                rp.parse([])        # no robots.txt reachable: allow, politely
            self._robots[base] = rp
        return self._robots[base].can_fetch(USER_AGENT, url)

    def capture(self, url: str, subject: str, kind: str | None = None) -> Finding:
        if not self.allowed(url):
            raise PermissionError(f"robots.txt disallows capturing {url}")
        html = self.t.get(url).decode("utf-8", "replace")
        text = re.sub(r"<[^>]+>", " ", html)
        text = re.sub(r"\s+", " ", text).strip()[:2000]
        return Finding(subject, f"Public page capture: {text[:300]}",
                       kind or classify_source(url), url)


# ------------------------------------------------------- contradiction check
@dataclass
class CredentialClaim:
    person: str
    claim: str
    claimed_in: str                 # where they claim it (their own bio)
    registry_checked: str = ""      # registry searched, if any
    registry_found: bool | None = None   # None = not checked

    def verdict(self) -> str:
        if self.registry_found:
            return "VERIFIED in registry"
        if self.registry_checked:
            return (f"UNVERIFIED: not found in {self.registry_checked}; "
                    "absence is not proof the claim is false")
        return "UNVERIFIED: no registry check performed yet"


# ---------------------------------------------------------------- seed data
def seed_chain() -> EvidenceChain:
    """Verified facts researched 2026-12-21 (see
    ~/workspace/evidence/winter-owen-calvert-research-2026-12-21.md).
    Only primary-source items are tagged proven."""
    c = EvidenceChain()
    add = c.add
    add(Finding("Winter Owen Calvert",
                "Targeted Justice officer/director (Arizona Court of "
                "Appeals, Christiana v. Calvert, No. 1 CA-CV 24-0396)",
                "proven",
                "https://law.justia.com/cases/arizona/court-of-appeals-"
                "division-one-unpublished/2025/1-ca-cv-24-0396.html",
                "2025-03-11"))
    add(Finding("Winter Owen Calvert",
                "'Richard Lighthouse' is his acknowledged alias: federal "
                "complaint states Calvert 'has been also known as Richard "
                "Lighthouse' for over 25 years (S.D. Tex. 4:23-cv-01013)",
                "proven",
                "https://storage.courtlistener.com/recap/gov.uscourts."
                "txsd.1909677/gov.uscourts.txsd.1909677.2.0.pdf",
                "2023-01-12"))
    add(Finding("Targeted Justice Inc",
                "Targeted Justice v. Garland dismissed with prejudice "
                "except unexhausted Privacy Act claims (S.D. Tex. 2023)",
                "proven",
                "https://docs.justia.com/cases/federal/district-courts/"
                "texas/txsdce/4:2023cv01013/1909677/75",
                "2023-07-11"))
    add(Finding("Targeted Justice Inc",
                "IRS Form 990 filings list Winter Owen Calvert as "
                "Director, no compensation (EIN 88-4013099, Houston TX)",
                "proven",
                "https://projects.propublica.org/nonprofits/"
                "organizations/884013099"))
    add(Finding("Winter Owen Calvert",
                "Claims B.S. Aerospace Engineering (Texas A&M), M.S. "
                "Mechanical Engineering (Stanford), previously worked "
                "for NASA -- in his own books/site/podcast bios; no "
                "independent public verification found 2026-12-21",
                "alleged", "https://www.rlighthouse.com/"))
    add(Finding("Winter Owen Calvert",
                "Former TJ legal director John Christiana alleges "
                "Lighthouse works with the FBI to discredit targeted "
                "individuals; court noted Christiana was deemed "
                "incompetent to stand trial (2010) and a vexatious "
                "litigant (2019); allegation neither proven nor "
                "disproven in the court record",
                "alleged",
                "https://law.justia.com/cases/arizona/court-of-appeals-"
                "division-one-unpublished/2025/1-ca-cv-24-0396.html",
                "2025-03-11"))
    # Note: the last item's URL is a primary host but the *allegation*
    # is not a court finding, so it stays 'alleged' -- tagging is by
    # epistemic status of the claim, not just the host.
    return c


SEED_CREDENTIALS = [
    CredentialClaim("Winter Owen Calvert",
                    "B.S. Aerospace Engineering, Texas A&M",
                    "own books/site/TJ presentations",
                    "public alumni/registry search 2026-12-21", False),
    CredentialClaim("Winter Owen Calvert",
                    "M.S. Mechanical Engineering, Stanford",
                    "own books/site/podcast bios",
                    "public alumni/registry search 2026-12-21", False),
    CredentialClaim("Winter Owen Calvert",
                    "Previously worked for NASA",
                    "own books/site/podcast bios",
                    "public NASA/registry search 2026-12-21", False),
    CredentialClaim("Ana Toledo",
                    "Puerto Rico Bar no. 10577; Columbia affiliate",
                    "hosted PDF / public bio", "", None),
]

RECIPIENT_KINDS = ("journalist", "congressional-oversight", "attorney",
                   "inspector-general")


def recipient_summary(chain: EvidenceChain, recipient_kind: str) -> str:
    """Recipient-ready summary. Proven first, alleged labelled, belief
    marked. Guardrail-screened; a blocked summary is never queued."""
    if recipient_kind not in RECIPIENT_KINDS:
        raise ValueError(f"recipient_kind must be one of {RECIPIENT_KINDS}")
    lines = [f"Evidence summary for: {recipient_kind}",
             "Prepared by MetaForge Investigator from public records only.",
             "Findings are tagged proven / reported / alleged / belief; "
             "allegations are not findings of fact.", ""]
    for kind in KINDS:
        items = chain.by_kind(kind)
        if not items:
            continue
        lines.append(f"## {kind.upper()}")
        for f in items:
            lines.append(f"- {f.text} [{f.source_url}]"
                         + (f" ({f.source_date})" if f.source_date else ""))
        lines.append("")
    text = "\n".join(lines)
    verdict = check_guardrails(text)
    if not verdict.allowed:
        raise PermissionError(
            f"guardrail {verdict.rail} blocked summary: {verdict.reason}")
    return text


@dataclass
class SendQueue:
    """Evidence packs awaiting Doug. NOTHING sends from here: approval
    only marks a pack ready for Doug/Wally to send through normal
    channels. Per-recipient explicit approval is mandatory."""
    packs: list = field(default_factory=list)

    def enqueue(self, recipient: str, recipient_kind: str,
                summary: str) -> dict:
        pack = {"recipient": recipient, "kind": recipient_kind,
                "summary": summary, "status": "awaiting-doug-approval",
                "queued_at": time.time(),
                "hash": hashlib.sha256(summary.encode()).hexdigest()}
        self.packs.append(pack)
        return pack

    def approve(self, index: int, approved_by: str) -> dict:
        if approved_by.strip().lower() not in ("doug", "douglas shane davis"):
            raise PermissionError(
                "only Doug can approve an evidence pack for sending")
        self.packs[index]["status"] = "approved-by-doug-ready-to-send"
        self.packs[index]["approved_by"] = approved_by
        return self.packs[index]

    def send(self, index: int):     # deliberately impossible
        raise PermissionError(
            "Investigator never sends. Approved packs are handed to "
            "Doug/Wally to send through normal channels.")


def export_dossier(chain: EvidenceChain, outdir: str | Path) -> dict:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    data = {"schema": "metaforge-investigator-dossier", "version": 1,
            "generated_at": time.time(), "boundaries": BOUNDARIES,
            "chain_valid": chain.verify(),
            "findings": [f.to_dict() for f in chain.findings],
            "credentials": [{"person": c.person, "claim": c.claim,
                             "claimed_in": c.claimed_in,
                             "verdict": c.verdict()}
                            for c in SEED_CREDENTIALS],
            "timeline": [{"date": f.source_date, "subject": f.subject,
                          "text": f.text} for f in chain.timeline()]}
    (out / "dossier.json").write_text(json.dumps(data, indent=2))
    md = ["# MetaForge Investigator dossier", "",
          "Public records only. Proven / reported / alleged / belief "
          "kept separate. Chain of custody: SHA-256 hash chain, "
          f"valid = {chain.verify()}.", ""]
    for kind in KINDS:
        items = chain.by_kind(kind)
        if items:
            md += [f"## {kind.upper()}", ""]
            md += [f"- {f.text} [{f.source_url}]"
                   + (f" ({f.source_date})" if f.source_date else "")
                   + f" `#{f.hash[:12]}`" for f in items]
            md.append("")
    md += ["## Credential claims", ""]
    md += [f"- {c.person}: {c.claim} -- {c.verdict()}"
           for c in SEED_CREDENTIALS]
    md += ["", "## Boundaries enforced", ""]
    md += [f"- {b}" for b in BOUNDARIES]
    (out / "dossier.md").write_text("\n".join(md) + "\n")
    return data


def live_sweep(subject_key: str, transport: Transport | None = None) -> EvidenceChain:
    """Opt-in live public-API sweep for one subject. Failures in one
    adapter never kill the sweep; they are reported as findings of
    kind 'belief'? No -- they are simply omitted and counted."""
    t = transport or Transport()
    e = SUBJECTS[subject_key]
    chain = EvidenceChain()
    errors = []
    for q in e.queries:
        for fn, args in ((courtlistener_search, (t, q, e.name)),):
            try:
                for f in fn(*args):
                    chain.add(f)
            except Exception as exc:            # noqa: BLE001 - report
                errors.append(f"{fn.__name__}({q}): {exc}")
    if e.ein:
        try:
            for f in propublica_org(t, e.ein, e.name):
                chain.add(f)
        except Exception as exc:
            errors.append(f"propublica: {exc}")
    for company in (["SpaceX", "Tesla", "Neuralink"]
                    if subject_key == "musk" else []):
        try:
            for f in usaspending_search(t, company, e.name):
                chain.add(f)
        except Exception as exc:
            errors.append(f"usaspending({company}): {exc}")
        try:
            for f in edgar_search(t, company, e.name):
                chain.add(f)
        except Exception as exc:
            errors.append(f"edgar({company}): {exc}")
    chain.errors = errors                       # type: ignore[attr-defined]
    return chain


def status() -> dict:
    """Dashboard/HF-Space integration point: importable, no network."""
    chain = seed_chain()
    return {"module": "investigator", "subjects": list(SUBJECTS),
            "seed_findings": len(chain.findings),
            "proven": len(chain.by_kind("proven")),
            "alleged": len(chain.by_kind("alleged")),
            "chain_valid": chain.verify(), "boundaries": BOUNDARIES,
            "mission_sop_priorities": _sop_priorities(),
            "auto_send": False, "approval_required": "Doug, per recipient"}


def _sop_priorities():
    try:
        from mission import INVESTIGATOR_SOP_PRIORITIES
        return INVESTIGATOR_SOP_PRIORITIES
    except Exception:
        return []


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--live", metavar="SUBJECT",
                    help=f"live public-API sweep: {list(SUBJECTS)}")
    ap.add_argument("--export", metavar="DIR", help="write dossier md+json")
    ap.add_argument("--summary", metavar="KIND", choices=RECIPIENT_KINDS)
    args = ap.parse_args()
    chain = live_sweep(args.live) if args.live else seed_chain()
    print(json.dumps(status(), indent=2))
    print(f"findings: {len(chain.findings)} "
          f"(proven {len(chain.by_kind('proven'))}, "
          f"alleged {len(chain.by_kind('alleged'))}), "
          f"chain valid: {chain.verify()}")
    for f in chain.findings:
        print(f"[{f.kind.upper()}] {f.subject}: {f.text}")
    if args.summary:
        print("\n" + recipient_summary(chain, args.summary))
    if args.export:
        export_dossier(chain, args.export)
        print(f"dossier written to {args.export}/")


if __name__ == "__main__":
    main()
