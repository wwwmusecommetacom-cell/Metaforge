import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datetime import date
from wave16_mission_tools import *

import unittest
class TestWave16(unittest.TestCase):
    def test_proven_requires_source(self):
        try:
            Claim("x", Grade.PROVEN); assert False
        except ValueError: pass

    def test_grade_never_upgrades(self):
        c = Claim("belief", Grade.BELIEF)
        try:
            c.downgrade_only(Grade.PROVEN); assert False
        except ValueError: pass
        assert Claim("r", Grade.REPORTED).downgrade_only(Grade.ALLEGED).grade is Grade.ALLEGED

    def test_redact_pii(self):
        out = redact("call 269-555-1234 mail a@b.com ssn 123-45-6789 at 12 Main Street")
        assert "269" not in out and "a@b.com" not in out and "123-45" not in out

    def test_safety_screen_blocks_unlawful(self):
        assert not safety_screen("hack into their server")["allowed"]
        assert safety_screen("file a FOIA request")["allowed"]

    def test_planner_covers_sources(self):
        plan = PublicRecordsPlanner().plan("Targeted Justice", ein="88-4013099")
        names = {p["source"] for p in plan}
        assert {"CourtListener", "USAspending", "FOIA"} <= names

    def test_foia_letter_and_gate(self):
        r = FOIARequestGenerator().generate("FBI", "Douglas Shane Davis", "records about me",
                                            "2021-01-01", "2026-12-22")
        assert r["status"] == "awaiting_doug" and r["auto_send"] is False
        assert "fee waiver" in r["letter"]

    def test_foia_deadline_skips_weekends(self):
        d = FOIARequestGenerator.deadline(date(2026, 12, 21), 20)  # Monday
        assert d.weekday() < 5 and (d - date(2026, 12, 21)).days >= 26

    def test_custody_chain_tamper_evident(self):
        c = ChainOfCustody(); c.add("screenshot", "Doug", "2026-12-20")
        c.add("screenshot", "Wally", "2026-12-21")
        assert c.verify()
        c.entries[0]["item"] = "forged"
        assert not c.verify()

    def test_timeline_contradiction_and_undated(self):
        evs = [Event("2024-01-05", "denied", Grade.REPORTED, "agency"),
               Event("2024-01-05", "released", Grade.ALLEGED, "agency"),
               Event("sometime", "unknown date event")]
        tl = Timeline(evs)
        assert tl.contradictions()
        assert tl.ordered()[-1].text == "unknown date event"
        assert parse_date("sometime") is None

    def test_timeline_gaps(self):
        evs = [Event("2023-01-01", "a"), Event("2024-06-01", "b")]
        assert Timeline(evs).gaps()[0]["days"] > 180

    def test_packet_completeness_and_gate(self):
        sections = {k: "x" for k in PACKET_SECTIONS}
        r = ComplaintPacketBuilder().build("Michigan AG", sections,
                                          [Claim("opinion", Grade.BELIEF)])
        assert r["completeness"] == 1.0 and r["status"] == "awaiting_doug"
        assert "[belief]" in r["packet"] and r["auto_send"] is False

    def test_support_finder(self):
        assert any("988" in r["resource"] for r in SupportResourceFinder().find("crisis"))
        assert SupportResourceFinder().find("legal")

    def test_pattern_belief_not_proven(self):
        reports = [Claim("surveillance vehicle following", Grade.BELIEF) for _ in range(4)]
        pats = PatternDetector().detect(reports, 3)
        assert pats and all(p["strength"] == "belief-only lead" for p in pats)
        assert all("not causation" in p["warning"] for p in pats)

    def test_benchmark(self):
        b = benchmark()
        assert b["packet_completeness_gain_vs_naive"] > 0.3
        assert b["contradiction_recall"] == 1.0

    def test_core_guardrails(self):
        core = MissionToolsCore()
        assert core.god_first and core.mental_privacy and core.auto_send is False
