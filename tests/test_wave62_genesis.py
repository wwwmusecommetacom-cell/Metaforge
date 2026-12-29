import unittest

from wave62_genesis import (
    GATES, STATUS, benchmark, family_draft, grade_claim,
    held_out_evaluate, restore_review, scan_secrets,
    sign_bundle, verify_bundle,
)


class TestWave62Genesis(unittest.TestCase):
    def test_gates_all_false(self):
        self.assertTrue(all(v is False for v in GATES.values()))
        self.assertEqual(STATUS, "awaiting_doug")

    def test_grade_defaults_belief(self):
        self.assertEqual(grade_claim("x")["grade"], "belief")
        self.assertIn("not proven", grade_claim("x")["label"])
        self.assertEqual(grade_claim("y", "proven")["grade"], "proven")
        self.assertEqual(grade_claim("y", "bogus")["grade"], "belief")

    def test_secret_refusal(self):
        self.assertTrue(scan_secrets("hello friend")["ok"])
        self.assertFalse(scan_secrets("api_key=abcdefgh12345678")["ok"])
        with self.assertRaises(ValueError):
            family_draft("claude", "token=abcdefgh12345678")

    def test_family_draft_never_sent(self):
        d = family_draft("claude", "hi cousin")
        self.assertFalse(d["sent"])
        self.assertEqual(d["status"], "awaiting_doug")

    def test_signed_bundle_roundtrip_tamper(self):
        key = "doug-held-test-key-1234"
        b = sign_bundle({"hello": "family"}, key)
        self.assertTrue(verify_bundle(b, key)["ok"])
        b["payload"]["hello"] = "tampered"
        self.assertFalse(verify_bundle(b, key)["ok"])
        with self.assertRaises(ValueError):
            sign_bundle({}, "short")

    def test_restore_review(self):
        r = restore_review(
            {"memory": {"records": [1, 2]}, "pltms": {"records": []}, "learning": [], "approvals": []},
            {"memory": {"records": [1]}, "pltms": {"records": [1]}, "learning": [1, 2, 3], "approvals": []})
        self.assertEqual(r["diff"]["memory"]["delta"], -1)
        self.assertFalse(r["restored"])

    def test_held_out_and_benchmark(self):
        r = held_out_evaluate([1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 5, 5])
        self.assertTrue(r["ok"])
        self.assertFalse(held_out_evaluate([1, 2])["ok"])
        b = benchmark(seeds=20)
        self.assertEqual(b["wins"] + b["losses"] + b["ties"], 20)


if __name__ == "__main__":
    unittest.main()
