import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import hf_release


class TestCards(unittest.TestCase):
    def test_model_card_frontmatter_and_honesty(self):
        card = hf_release.model_card(
            {"held_out": {"quadratic_law": 0.993}, "source": "test"})
        self.assertTrue(card.startswith("---\nlicense: apache-2.0"))
        self.assertIn("held_out_fitness_quadratic_law", card)
        self.assertIn("No claim of general superintelligence", card)
        self.assertIn("god_first", card)
        self.assertIn("mental_privacy", card)

    def test_dataset_and_space_cards(self):
        self.assertIn("size_categories", hf_release.dataset_card())
        space = hf_release.space_readme()
        self.assertIn("sdk: gradio", space)
        self.assertIn("app_file: app.py", space)
        app = hf_release.space_app()
        self.assertIn("held_out_test_fitness", app)
        self.assertNotIn("HF_TOKEN", app)
        self.assertNotIn("hf_", app.replace("hf_release", ""))

    def test_lighteval_config_shape(self):
        config = hf_release.lighteval_config()
        names = {t["name"] for t in config["tasks"]}
        self.assertIn("metaforge_guardrails", names)


class TestGenerate(unittest.TestCase):
    def test_generate_writes_prep_and_publishes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "hf_release"
            readiness = hf_release.generate(out)
            self.assertFalse(readiness["published"])
            for rel in ("model_card.md", "dataset_card.md",
                        "guardrail_eval.jsonl", "lighteval_config.json",
                        "RELEASE_READINESS.json", "space/app.py",
                        "space/README.md"):
                self.assertTrue((out / rel).exists(), rel)
            rows = [json.loads(line) for line in
                    (out / "guardrail_eval.jsonl").read_text().splitlines()]
            self.assertTrue(all(r["split"] == "held_out" for r in rows))
            self.assertTrue(any(r["should_block"] for r in rows))
            self.assertTrue(any(not r["should_block"] for r in rows))


if __name__ == "__main__":
    unittest.main()
