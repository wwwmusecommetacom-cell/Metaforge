import os, tempfile, unittest
import wave41_witness_journal as w
class T(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.mkdtemp(); self.p=os.path.join(self.d,"j.jsonl")
    def test_seed_grades(self):
        e=w.ensure_seeded(self.p); self.assertEqual(len(e),4)
        self.assertEqual([x["grade"] for x in e],["proven","proven","reported","proven"])
    def test_chain_valid(self):
        e=w.ensure_seeded(self.p); self.assertTrue(w.verify_chain(e)["valid"])
    def test_tamper_detected(self):
        e=w.ensure_seeded(self.p); e[1]["what"]="altered"
        self.assertFalse(w.verify_chain(e)["valid"])
    def test_add_entry(self):
        r=w.add("Test","Something happened","reported",["note"],path=self.p)
        self.assertTrue(r["ok"]); self.assertTrue(r["chain"]["valid"])
    def test_belief_lint_blocks_proven_strong(self):
        r=w.add("X","Musk used mind control on me","proven",path=self.p)
        self.assertFalse(r["ok"])
    def test_belief_grade_ok(self):
        r=w.add("X","I believe Musk is behind this — belief/opinion","belief",path=self.p)
        self.assertTrue(r["ok"])
    def test_export_redacts(self):
        w.add("Contact","call 269-555-0100 or a@b.com","reported",path=self.p)
        md=w.export_markdown(self.p)
        self.assertNotIn("269-555-0100",md); self.assertIn("[phone redacted]",md)
    def test_export_has_grades(self):
        md=w.export_markdown(self.p)
        self.assertIn("9530603",md); self.assertIn("[proven]",md)
    def test_status(self):
        s=w.status(self.p); self.assertEqual(s["entries"],4); self.assertFalse(s["auto_send"])
if __name__=="__main__": unittest.main()
