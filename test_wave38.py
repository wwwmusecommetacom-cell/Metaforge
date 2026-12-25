import json, os, tempfile, unittest
from pathlib import Path
import wave38_local_brain as w
import wave31_triggers as t

class Wave38(unittest.TestCase):
    def test_dataset_valid(self):
        v=w.validate_dataset(w.build_examples())
        self.assertEqual(v["errors"],[]); self.assertTrue(v["aitraining_sft_ready"])
        self.assertGreaterEqual(v["examples"],30)
    def test_belief_marking(self):
        self.assertEqual(w.validate_dataset(w.build_examples())["belief_marking_rate"],1.0)
    def test_no_secrets(self):
        blob=json.dumps(w.build_examples())
        self.assertNotIn("MODEL_API_KEY=",blob)
        self.assertIsNone(w.SECRET_RE.search(blob))
    def test_write_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.jsonl"; r=w.write_dataset(p)
            self.assertEqual(len(w.load_dataset(p)),r["examples"])
    def test_shipped_dataset_matches_builder(self):
        self.assertEqual(len(w.load_dataset()),len(w.build_examples()))
    def test_local_fallback_answer(self):
        r=w.answer_local("Is Elon Musk behind Targeted Justice?",env={})
        self.assertTrue(r["ok"]); self.assertIn("belief",r["reply"].lower())
        self.assertFalse(r["auto_send"]); self.assertFalse(r["network"])
    def test_status_no_model(self):
        s=w.local_brain_status(env={})
        self.assertEqual(s["mode"],"deterministic-fallback"); self.assertEqual(s["spent_usd"],0.0)
    def test_status_model_present(self):
        with tempfile.TemporaryDirectory() as d:
            s=w.local_brain_status(env={"METAFORGE_LOCAL_MODEL":d})
            self.assertEqual(s["mode"],"local-model"); self.assertTrue(s["model_present"])
    def test_benchmark_losses_honest(self):
        b=w.benchmark(); self.assertTrue(b["losses"]); self.assertFalse(b["network"])
    def test_trigger_wave38(self):
        r=t.run_trigger("wave38"); self.assertTrue(r["ok"])
        r2=t.run_trigger("localbrain"); self.assertTrue(r2["ok"])
    def test_training_script_lora_config(self):
        src=Path("training/train_lora.py").read_text()
        for k in ("LoraConfig","target_modules","q_proj","SFTTrainer"):
            self.assertIn(k,src)
    def test_gates(self):
        self.assertFalse(w.AUTO_SEND); self.assertFalse(w.AUTO_MERGE)
        self.assertFalse(w.AUTO_DEPLOY); self.assertTrue(w.GOD_FIRST)

if __name__=="__main__":
    unittest.main()
