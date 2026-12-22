import unittest
from datetime import date

from wave19_lawful_offense import (
    AUTO_SEND, Ally, CoalitionBuilder, EscalationLadder, FOIAAppealReadiness,
    GradedClaim, LawfulOffenseCore, MediaOutreachPlanner,
    NarrativeCounterMessaging, Outlet, PressureCampaignScheduler,
    WhistleblowerProtection, add_business_days, benchmark,
)


class TestWave19(unittest.TestCase):
    def test_proven_needs_source(self):
        with self.assertRaises(ValueError):
            GradedClaim("x", "proven")

    def test_belief_labeled_opinion(self):
        self.assertTrue(GradedClaim("y", "belief").render()
                        .startswith("In my opinion"))

    def test_media_cap_and_optout(self):
        p = MediaOutreachPlanner(max_contacts_per_week=2)
        p.opt_out("bad")
        outlets = [Outlet(f"o{i}", "local", .5, .5, .9 - i * .01)
                   for i in range(6)] + [Outlet("bad", "local", 1, 1, 1)]
        plan = p.plan(outlets, [GradedClaim("evidence", "reported")], weeks=2)
        weeks = {}
        for s in plan["schedule"]:
            weeks[s["week"]] = weeks.get(s["week"], 0) + 1
            self.assertEqual(s["status"], "awaiting_doug")
        self.assertTrue(all(v <= 2 for v in weeks.values()))
        self.assertNotIn("bad", [s["outlet"] for s in plan["schedule"]])
        self.assertFalse(plan["auto_send"])

    def test_private_contact_excluded(self):
        p = MediaOutreachPlanner()
        plan = p.plan([Outlet("priv", "local", 1, 1, 1, public_contact=False)],
                      [])
        self.assertEqual(plan["schedule"], [])

    def test_business_days_skip_weekend(self):
        # 2026-12-22 is a Tuesday; +20 business days lands on a weekday
        d = add_business_days(date(2026, 12, 22), 20)
        self.assertLess(d.weekday(), 5)

    def test_campaign_schedule_gated(self):
        s = PressureCampaignScheduler().schedule(date(2026, 12, 22))
        self.assertEqual(len(s), 8)
        self.assertTrue(all(x["status"] == "awaiting_doug" for x in s))
        self.assertTrue(all(not x["auto_send"] for x in s))

    def test_overdue(self):
        c = PressureCampaignScheduler()
        od = c.overdue(date(2026, 1, 1), date(2026, 12, 22), {"foia_filed"})
        self.assertIn("foia_deadline", od)
        self.assertNotIn("foia_filed", od)

    def test_ladder_gap(self):
        r = EscalationLadder().next_rung(0.1, {"agency"})
        self.assertEqual(r["rung"], "appeal")
        self.assertFalse(r["ready"])
        self.assertAlmostEqual(r["gap"], 0.1)

    def test_foia_readiness(self):
        f = FOIAAppealReadiness()
        low = f.assess({"request_copy"})
        self.assertFalse(low["appeal_ready"])
        full = f.assess(set(FOIAAppealReadiness.ITEMS))
        self.assertTrue(full["lawsuit_ready"])
        no_counsel = f.assess(set(FOIAAppealReadiness.ITEMS) - {"counsel_review"})
        self.assertFalse(no_counsel["lawsuit_ready"])

    def test_counter_message_safe(self):
        r = NarrativeCounterMessaging().respond(
            "delusional_dismissal",
            [GradedClaim("he is behind it", "belief"),
             GradedClaim("filed four complaints", "reported")])
        self.assertIn("In my opinion", r["message"])
        self.assertTrue(r["opinion_labeled"])
        self.assertFalse(r["auto_send"])

    def test_coalition_no_astroturf(self):
        plan = CoalitionBuilder().plan(
            [Ally("Legal Aid", "legal", .9, .8),
             Ally("Hidden", "x", 1, 1, public=False)],
            "investigate targeted-individual harassment")
        self.assertEqual([s["ally"] for s in plan["sequence"]], ["Legal Aid"])
        self.assertFalse(plan["astroturf"])

    def test_unlawful_blocked(self):
        with self.assertRaises(ValueError):
            CoalitionBuilder().plan([], "hack their servers")

    def test_whistleblower(self):
        w = WhistleblowerProtection()
        self.assertFalse(w.assess(set())["protected"])
        self.assertTrue(w.assess(set(WhistleblowerProtection.CHECKS))["protected"])

    def test_core_tick(self):
        core = LawfulOffenseCore()
        dash = core.tick(date(2026, 12, 22), 0.5)
        self.assertTrue(dash["god_first"] and dash["lawful_only"])
        self.assertFalse(dash["auto_send"] or dash["auto_deploy"])
        self.assertEqual(len(core.journal), 1)

    def test_benchmark_planner_beats_adhoc(self):
        b = benchmark(30)
        self.assertGreater(b["coverage_diff_mean"], 0)
        self.assertGreater(b["ci95"][0], 0)
        self.assertGreaterEqual(b["wins"], 25)


if __name__ == "__main__":
    unittest.main()
