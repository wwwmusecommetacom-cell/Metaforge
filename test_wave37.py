import tempfile, unittest
import wave37_exponential as w
import wave29_chat as chat

class Wave37(unittest.TestCase):
    def test_gates(self):
        self.assertFalse(w.AUTO_SEND); self.assertFalse(w.AUTO_MERGE)
        self.assertFalse(w.AUTO_DEPLOY); self.assertTrue(w.GOD_FIRST)
    def test_belief_lint(self):
        ok, issues, fixed = w.belief_lint("Elon Musk runs Targeted Justice.")
        self.assertFalse(ok); self.assertIn("belief/opinion", fixed)
        ok2, _, _ = w.belief_lint("Doug's belief: Musk is behind it.")
        self.assertTrue(ok2)
    def test_brain_local_fallback_and_cache(self):
        b = w.Brain(mode="local", env={})
        r1 = b.think("how do we end gangstalking lawfully?")
        r2 = b.think("how do we end gangstalking lawfully?")
        self.assertEqual(r1["brain"], "local")
        self.assertTrue(r2["cached"]); self.assertFalse(r1["auto_send"])
    def test_brain_ember_mock_transport(self):
        def transport(url, payload, key):
            return {"choices": [{"message": {"content":
                    "Graded answer. God first."}}],
                    "usage": {"prompt_tokens": 10,
                              "completion_tokens": 5}}
        b = w.Brain(mode="ember", env={"MODEL_API_KEY": "test"},
                    transport=transport)
        r = b.think("hello")
        self.assertEqual(r["brain"], "ember")
        self.assertIn("Graded", r["reply"])
    def test_brain_chat_commands(self):
        r = chat.handle_message("brain: local")
        self.assertTrue(r["ok"]); self.assertEqual(r["brain"]["mode"], "local")
        r = chat.handle_message("run brain")
        self.assertTrue(r["ok"])
    def test_ensemble(self):
        e = w.ensemble("how do we end gangstalking lawfully?")
        self.assertEqual(e["agreement"], 1.0)
        self.assertGreater(e["facts"], 0)
        self.assertGreater(e["critique_points"], 0)
    def test_proposals_at_least_three_awaiting(self):
        g = w.generate_proposals()
        self.assertGreaterEqual(g["count"], 3)
        self.assertTrue(all(p["status"] == "awaiting_doug"
                            for p in g["proposals"]))
        self.assertTrue(all(not p["auto_merge"]
                            for p in g["proposals"]))
    def test_approve_writes_patch_only(self):
        with tempfile.TemporaryDirectory() as td:
            w.queue_proposals(td)
            r = w.approve_proposal("w37-001", td)
            self.assertTrue(r["ok"]); self.assertFalse(r["pushed"])
            self.assertFalse(r["auto_merge"])
    def test_hot_reload_unchanged_and_force(self):
        hr = w.HotReloader(modules=("wave36_aupr_teeth",))
        r = hr.check_and_reload()
        self.assertEqual(r["results"][0]["action"], "unchanged")
        r = hr.check_and_reload(force="wave36_aupr_teeth")
        self.assertEqual(r["results"][0]["action"], "reloaded")
        self.assertEqual(hr.versions["wave36_aupr_teeth"], 2)
    def test_kg_and_memory_and_curriculum(self):
        self.assertGreater(w.knowledge_graph()["entity_count"], 0)
        m = w.memory_consolidation(
            [{"text": "A fact", "grade": "belief"},
             {"text": "a fact", "grade": "proven"}])
        self.assertEqual(m["kept_count"], 1)
        self.assertEqual(m["kept"][0]["grade"], "proven")
        self.assertGreater(w.curriculum()["mean_confidence"], 0)
    def test_benchmark_honest_parity(self):
        b = w.benchmark()
        self.assertEqual(b["avg_w36_conf"], b["avg_w37_conf"])
        self.assertTrue(b["brain_cache_hit"])
        self.assertIn("parity", b["honest"])
    def test_sandbox_trial_no_real_touch(self):
        r = w.sandbox_trial("", test_files=("test_wave36.py",),
                            timeout=180)
        self.assertTrue(r["sandbox"])
        self.assertFalse(r["real_tree_touched"])

if __name__ == "__main__":
    unittest.main()
