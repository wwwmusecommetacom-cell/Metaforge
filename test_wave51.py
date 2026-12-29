import unittest
import wave51_mega_cookbook as w

class Wave51(unittest.TestCase):
    def test_index(self):
        idx = w.knowledge_index()
        self.assertEqual(set(idx["sources"]), {"openai","microsoft","google","huggingface"})
        self.assertGreaterEqual(idx["total_recipes"], 30)
        self.assertFalse(idx["auto_spend"])
    def test_structured(self):
        s = w.structured_output_schema("a", {"x": {"type": "string"}})
        self.assertTrue(w.validate_structured({"x": "1"}, s)["ok"])
        self.assertFalse(w.validate_structured({"x": "1", "y": 2}, s)["ok"])
        self.assertFalse(w.validate_structured({}, s)["ok"])
    def test_tool_choice(self):
        self.assertTrue(w.tool_choice_plan([{"name": "search"}])["ok"])
        self.assertFalse(w.tool_choice_plan([{"name": "search"}], choice="nope")["ok"])
    def test_eval(self):
        self.assertEqual(w.eval_harness([{"got": "a", "want": "a"}])["score"], 1.0)
    def test_finetune_validator(self):
        bad = w.finetune_dataset_validator([{"messages": [{"role": "user", "content": "x"}]}])
        self.assertFalse(bad["ok"])
    def test_moderation(self):
        self.assertTrue(w.moderation_gate("doxx him")["flagged"])
        self.assertFalse(w.moderation_gate("hello friend")["flagged"])
    def test_plans_gated(self):
        for p in [w.agents_handoff_plan(["a"]), w.autogen_group_chat(["a"]),
                  w.kernel_plugin_registry(["p"]), w.live_api_plan(), w.hf_recipe_index()]:
            self.assertFalse(p["auto_send"]); self.assertFalse(p["network"])
    def test_run(self):
        r = w.run()
        self.assertEqual(r["module"], "wave51")
        self.assertTrue(r["benchmark"]["structured_ok"])
        self.assertEqual(w.run("openai")["license"], "MIT")
        self.assertEqual(w.run("google")["license"], "Apache-2.0")

if __name__ == "__main__":
    unittest.main()
