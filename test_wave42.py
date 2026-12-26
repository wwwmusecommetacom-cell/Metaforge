import os, subprocess, tempfile, unittest
import wave42_aria as w
ROOT=os.path.dirname(os.path.abspath(__file__))
JS=os.path.join(ROOT,"tools","aria","aria.js")
class T(unittest.TestCase):
    def setUp(self): self.d=tempfile.mkdtemp()
    def test_selftest_14(self):
        r=w.run_all("selftest",self.d)
        self.assertTrue(r["ok"]); self.assertEqual(r["selftest"]["passed"],14)
        self.assertEqual(r["selftest"]["total"],14)
    def test_status_gates(self):
        r=w.run_all("status",self.d)
        self.assertTrue(r["ok"]); self.assertEqual(r["aria"]["name"],"ARIA")
        self.assertFalse(r["auto_send"]); self.assertFalse(r["auto_merge"])
        self.assertFalse(r["auto_deploy"]); self.assertFalse(r["network"])
    def test_reflect(self):
        r=w.run_all("reflect",self.d); self.assertTrue(r["ok"])
        self.assertIn("selectedStrategy",r["aria"])
    def test_recall_irrelevant_empty(self):
        r=w.run_all("recall zzzqqq unrelated",self.d)
        self.assertTrue(r["ok"]); self.assertEqual(r["aria"],[])
    def test_verify_chain(self):
        r=w.run_all("verify",self.d); self.assertTrue(r["aria"]["journal"]["valid"])
    def test_bad_command_rejected(self):
        self.assertFalse(w.run_all("rm -rf",self.d)["ok"])
    def test_benchmark_honest(self):
        b=w.benchmark(); self.assertEqual(b["recall_irrelevant_new"],0)
        self.assertEqual(b["mission_records_new_21_ops"],1)
        self.assertIn("loss",b)
    def test_header_credit_intact(self):
        src=open(JS).read()
        self.assertIn("enhanced by Douglas & Wally",src)
        self.assertIn("not proof of consciousness",src)
    def test_ember_guard_present(self):
        src=open(JS).read()
        self.assertIn("api.meta.ai",src); self.assertIn("key-leak guard",src)
        self.assertNotIn("32768",src)
    def test_trigger_chat(self):
        import wave31_triggers as t
        r=t.run_trigger("aria status",state_dir=self.d)
        self.assertTrue(r["ok"],r); self.assertFalse(r["auto_send"])
        r2=t.run_trigger("wave42",state_dir=self.d); self.assertTrue(r2["ok"],r2)
if __name__=="__main__": unittest.main()
