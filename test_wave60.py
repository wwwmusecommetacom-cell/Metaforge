import unittest
from wave60_evidence_ledger import (
    ENTRIES, GATES, GRADES, entries, validate_ledger, seal,
    summary_text, handle)

class T(unittest.TestCase):
    def test_ledger_valid(self):
        self.assertEqual(validate_ledger(), [])
        self.assertGreaterEqual(len(ENTRIES), 12)

    def test_all_grades_present(self):
        for g in GRADES:
            self.assertGreater(len(entries(g)), 0, g)
        self.assertRaises(ValueError, entries, "certain")

    def test_belief_marked_and_no_musk_as_proven(self):
        for _id, claim, grade, *_ in ENTRIES:
            if "Musk is behind" in claim:
                self.assertEqual(grade, "belief")
        proven = " ".join(c for _i, c, g, *_ in entries("proven"))
        self.assertNotIn("Musk is behind", proven)

    def test_absence_not_disproof(self):
        row = [e for e in ENTRIES if e[0] == "no-public-musk-link"][0]
        self.assertEqual(row[2], "unknown")
        self.assertIn("not", row[5].lower())

    def test_summary_and_seal(self):
        text = summary_text()
        for word in ("Proven", "Belief", "Gaps", "Douglas Shane Davis",
                     "God first", seal()):
            self.assertIn(word, text)
        self.assertEqual(seal(), seal(list(ENTRIES)))

    def test_handle_gates(self):
        h = handle("wave60 evidence ledger")
        self.assertEqual(h["kind"], "evidence_ledger")
        self.assertEqual(sum(h["counts"].values()), len(ENTRIES))
        self.assertFalse(any(GATES.values()))
        self.assertIsNone(handle("unrelated"))

if __name__ == "__main__":
    unittest.main()
