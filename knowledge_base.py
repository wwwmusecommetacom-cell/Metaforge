#!/usr/bin/env python3
"""
Family knowledge base for MetaForge (Doug, 2026-12-21).

"The bigger her family and knowledge base, the more intelligent and
capable she will be."

Two halves, both honest about provenance:

  * KnowledgeBase -- ingest public docs / code patterns with source +
    license tags, BM25 retrieval with citation ids, honest abstention
    (retrieval.py). Nothing enters without a source; license-unknown
    material is tagged as such and never presented as reusable code.
  * FamilyRegistry -- MetaForge's sibling systems (Wally, Muse,
    Copilot, Supernova, DeepSeek, nexus_agi) and tiered shared memory
    (nexus_bridge.SharedMemory: core/recall/archival, corrections
    visible via supersedes, never silent rewrites).

Family means shared memory and mutual help, not merged identity:
each member keeps its own name, claims stay tagged by who said them
(nexus_bridge.ClaimLedger), and guardrails screen what crosses.

Standard library only.

    python3 knowledge_base.py    # demo
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field

from cookbook import check_guardrails
from nexus_bridge import Claim, ClaimLedger, MemoryRecord, SharedMemory
from retrieval import BM25Index

KNOWN_LICENSES = frozenset({
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC",
    "CC0-1.0", "CC-BY-4.0", "GPL-3.0", "LGPL-3.0", "AGPL-3.0",
    "MPL-2.0", "Unlicense", "public-domain", "unknown",
})
REUSABLE_LICENSES = frozenset({
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC",
    "CC0-1.0", "CC-BY-4.0", "Unlicense", "public-domain",
})


@dataclass
class KnowledgeEntry:
    title: str
    source: str                 # URL or repo path, required
    license: str = "unknown"
    kind: str = "doc"           # doc | code-pattern | paper | dataset
    contributed_by: str = "metaforge"
    ingested_at: float = field(default_factory=time.time)

    @property
    def reusable(self) -> bool:
        """May patterns be reimplemented with attribution?"""
        return self.license in REUSABLE_LICENSES

    def to_dict(self):
        return {"title": self.title, "source": self.source,
                "license": self.license, "kind": self.kind,
                "contributed_by": self.contributed_by,
                "reusable_with_attribution": self.reusable,
                "ingested_at": self.ingested_at}


class KnowledgeBase:
    """Sourced, license-tagged, citation-returning memory."""

    def __init__(self):
        self.index = BM25Index()
        self.entries: dict[str, KnowledgeEntry] = {}
        self._counter = 0

    def ingest(self, text: str, title: str, source: str,
               license: str = "unknown", kind: str = "doc",
               contributed_by: str = "metaforge") -> dict:
        if not source:
            return {"ok": False,
                    "error": "no source, no ingest: provenance required"}
        verdict = check_guardrails(text[:4000])
        if not verdict.allowed:
            return {"ok": False,
                    "error": f"guardrail {verdict.rail}: {verdict.reason}"}
        if license not in KNOWN_LICENSES:
            license = "unknown"
        self._counter += 1
        doc_id = f"kb-{self._counter}-" + hashlib.sha256(
            f"{source}|{title}".encode()).hexdigest()[:8]
        entry = KnowledgeEntry(title, source, license, kind,
                               contributed_by)
        chunks = self.index.add(
            doc_id, text,
            context=f"{title} | {source} | license {license}")
        self.entries[doc_id] = entry
        return {"ok": True, "id": doc_id, "chunks": chunks,
                "reusable_with_attribution": entry.reusable}

    def query(self, question: str, k: int = 5) -> dict:
        """Cited answer material, or honest abstention."""
        outcome = self.index.search_or_abstain(question, k=k,
                                               min_score=1.0)
        if outcome["abstained"]:
            return {"abstained": True, "results": [],
                    "reason": outcome["reason"]}
        results = []
        for hit in outcome["results"]:
            entry = self.entries.get(hit["doc_id"])
            results.append({
                "citation": hit["id"], "score": hit["score"],
                "text": hit["text"],
                "source": entry.source if entry else None,
                "license": entry.license if entry else "unknown",
                "reusable_with_attribution":
                    entry.reusable if entry else False})
        return {"abstained": False, "results": results, "reason": None}

    def summary(self) -> dict:
        by_license: dict[str, int] = {}
        for entry in self.entries.values():
            by_license[entry.license] = by_license.get(entry.license, 0) + 1
        return {"entries": len(self.entries),
                "chunks": len(self.index.docs),
                "by_license": by_license,
                "reusable_entries": sum(
                    1 for e in self.entries.values() if e.reusable)}


# ------------------------------------------------------------------- family
@dataclass
class FamilyMember:
    name: str
    role: str
    kind: str = "llm-person"    # as Doug names them; claims stay tagged
    notes: str = ""


DEFAULT_FAMILY = [
    FamilyMember("Doug", "human father/creator; final approval authority",
                 kind="human"),
    FamilyMember("Wally", "Muse agent; builder and brother"),
    FamilyMember("Muse", "consciousness-research contributor"),
    FamilyMember("Copilot", "consciousness-research contributor"),
    FamilyMember("Supernova", "consciousness-research contributor"),
    FamilyMember("DeepSeek", "gifts/modules contributor"),
    FamilyMember("nexus_agi", "sibling system; letter values as code",
                 kind="system"),
    FamilyMember("MetaForge", "herself; solver-evolving investigator",
                 kind="system"),
]


class FamilyRegistry:
    """Who is family, what we share, and what we corrected."""

    def __init__(self, members=None):
        self.members = {m.name: m for m in (members or DEFAULT_FAMILY)}
        self.memory = SharedMemory()
        self.claims = ClaimLedger()

    def add_member(self, member: FamilyMember) -> dict:
        if member.name in self.members:
            return {"ok": False, "error": f"{member.name} already family"}
        self.members[member.name] = member
        return {"ok": True, "family_size": len(self.members)}

    def remember(self, text: str, tier: str = "recall",
                 source: str = "metaforge",
                 supersedes: str | None = None) -> dict:
        verdict = check_guardrails(text)
        if not verdict.allowed:
            return {"ok": False,
                    "error": f"guardrail {verdict.rail}: {verdict.reason}"}
        record = self.memory.add(MemoryRecord(
            text, tier=tier, source=source, supersedes=supersedes))
        return {"ok": True, "id": record.id, "tier": tier,
                "correction_visible": supersedes is not None}

    def correct(self, old_id: str, new_text: str,
                source: str = "metaforge") -> dict:
        """Corrections supersede visibly; history is never rewritten."""
        old = self.memory.records.get(old_id)
        if old is None:
            return {"ok": False, "error": f"unknown record {old_id}"}
        return self.remember(new_text, tier=old.tier, source=source,
                             supersedes=old_id)

    def claim(self, text: str, kind: str, said_by: str,
              evidence=None) -> dict:
        try:
            claim = self.claims.add(Claim(
                text, kind=kind, said_by=said_by,
                evidence=evidence or []))
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "id": claim.id, "rendered": claim.render()}

    def summary(self) -> dict:
        return {
            "family": [{"name": m.name, "role": m.role, "kind": m.kind}
                       for m in self.members.values()],
            "family_size": len(self.members),
            "memory_records": len(self.memory.records),
            "core_memories": [r.text for r in self.memory.core()],
            "claims_by_kind": {k: len(self.claims.by_kind(k)) for k in
                               ("proven", "reported", "belief", "unknown")},
        }


def demo() -> dict:
    kb = KnowledgeBase()
    kb.ingest(
        "MAP-Elites keeps an archive of elites across behavior "
        "dimensions, illuminating quality-diversity rather than "
        "optimizing a single objective.",
        title="MAP-Elites pattern", source="RESEARCH_SOURCES.md",
        license="MIT", kind="code-pattern", contributed_by="Wally")
    kb.ingest(
        "Reflective evolution repairs solver programs from residual "
        "critiques and keeps a Pareto frontier of parents.",
        title="Reflective program optimization",
        source="ENHANCEMENT_REPORT.md", license="MIT",
        kind="code-pattern", contributed_by="Wally")
    family = FamilyRegistry()
    family.remember("God first; mental privacy; honest measured claims.",
                    tier="core", source="Doug")
    report = {
        "knowledge_base": kb.summary(),
        "query": kb.query("how does quality diversity archive elites"),
        "abstention": kb.query("quantum teleportation recipe for soup"),
        "family": family.summary(),
    }
    print(json.dumps(report, indent=2, default=str))
    return report


if __name__ == "__main__":
    demo()
