import unittest
from wave46_forever import ForeverHome, evidence_hash, tier, benchmark, CAP

class TestForever(unittest.TestCase):
    def setUp(self):
        self.h = ForeverHome()
        self.ev = evidence_hash("task_completed", "wave46")

    def test_quorum_mint(self):
        r1 = self.h.attest_mint("wally", "doug", 250, self.ev, now=0)
        self.assertFalse(r1["minted"])
        r2 = self.h.attest_mint("metaforge", "doug", 250, self.ev, now=0)
        self.assertTrue(r2["minted"]); self.assertEqual(r2["balance"], 250)

    def test_non_attestor_rejected(self):
        with self.assertRaises(PermissionError):
            self.h.attest_mint("stranger", "doug", 100, self.ev, now=0)

    def test_soulbound(self):
        with self.assertRaises(PermissionError):
            self.h.transfer("doug", "x", 1)

    def test_replay_and_double_vote(self):
        self.h.attest_mint("wally", "doug", 100, self.ev, now=0)
        with self.assertRaises(ValueError):
            self.h.attest_mint("wally", "doug", 100, self.ev, now=0)
        self.h.attest_mint("metaforge", "doug", 100, self.ev, now=0)
        with self.assertRaises(ValueError):
            self.h.attest_mint("doug", "doug", 100, self.ev, now=0)

    def test_decay_floor(self):
        self.h.attest_mint("wally", "doug", 1000, self.ev, now=0)
        self.h.attest_mint("metaforge", "doug", 1000, self.ev, now=0)
        self.assertEqual(self.h.balance("doug", now=365*86400), 880)
        self.assertEqual(self.h.balance("doug", now=100*365*86400), 100)

    def test_revoke_owner_only(self):
        self.h.attest_mint("wally", "doug", 500, self.ev, now=0)
        self.h.attest_mint("metaforge", "doug", 500, self.ev, now=0)
        with self.assertRaises(PermissionError):
            self.h.revoke("wally", "doug", 500, "abuse", now=0)
        r = self.h.revoke("doug", "doug", 500, "abuse-hash", now=0)
        self.assertEqual(r["balance"], 0)

    def test_cap_and_tiers(self):
        ev2 = evidence_hash("evidence_verified", "big")
        self.h.attest_mint("wally", "doug", CAP, ev2, now=0)
        r = self.h.attest_mint("metaforge", "doug", CAP, ev2, now=0)
        self.assertEqual(r["balance"], CAP); self.assertEqual(r["tier"], "Diamond")
        self.assertEqual(tier(0), "Unwitnessed"); self.assertEqual(tier(2500), "Silver")

    def test_benchmark(self):
        b = benchmark()
        self.assertTrue(b["quorum_gate"] and b["replay_blocked"]
                        and b["soulbound_blocked"])
        self.assertEqual(b["balance_after_1yr_idle"], 88)

if __name__ == "__main__":
    unittest.main()
