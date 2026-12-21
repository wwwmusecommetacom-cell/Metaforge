"""Tool Forge + knowledge base tests (offline, subprocess sandbox)."""
import copy
import unittest

import tool_forge as tf
from cookbook import ToolRegistry
from knowledge_base import FamilyRegistry, KnowledgeBase


def spec(source, name="adder", description="add two numbers", **kw):
    return tf.ToolSpec(
        name=name, description=description, source=source,
        tests=kw.pop("tests", [{"args": {"a": 2, "b": 3}, "expected": 5}]),
        **kw)


class AstGateTests(unittest.TestCase):
    def test_pure_function_passes(self):
        self.assertTrue(tf.ast_gate("def tool(a, b):\n    return a + b\n").ok)

    def test_banned_imports(self):
        for src in ("import os\ndef tool():\n    return 1\n",
                    "import subprocess\ndef tool():\n    return 1\n",
                    "from socket import socket\ndef tool():\n    return 1\n"):
            self.assertFalse(tf.ast_gate(src).ok, src)

    def test_allowlisted_import_passes(self):
        src = "import math\ndef tool(x):\n    return math.sqrt(x)\n"
        self.assertTrue(tf.ast_gate(src).ok)

    def test_dunder_and_private_banned(self):
        self.assertFalse(tf.ast_gate(
            "def tool(x):\n    return x.__class__\n").ok)
        self.assertFalse(tf.ast_gate(
            "def tool(x):\n    return x._secret\n").ok)

    def test_eval_open_banned(self):
        self.assertFalse(tf.ast_gate(
            "def tool(x):\n    return eval(x)\n").ok)
        self.assertFalse(tf.ast_gate(
            "def tool(x):\n    return open(x)\n").ok)

    def test_size_limit(self):
        src = "def tool():\n" + "    x = 1\n" * 200 + "    return x\n"
        self.assertFalse(tf.ast_gate(src).ok)


class ForgeTests(unittest.TestCase):
    def test_forge_register_call(self):
        forge = tf.ToolForge()
        verdict = forge.forge(spec("def tool(a, b):\n    return a + b\n"))
        self.assertTrue(verdict["ok"], verdict)
        self.assertEqual(forge.call("adder", {"a": 4, "b": 5})["result"], 9)
        self.assertTrue(forge.verify_chain())

    def test_no_tests_no_registration(self):
        forge = tf.ToolForge()
        verdict = forge.forge(spec(
            "def tool(a, b):\n    return a + b\n", tests=[]))
        self.assertFalse(verdict["ok"])
        self.assertNotIn("adder", forge.tools)

    def test_failing_tests_rejected(self):
        forge = tf.ToolForge()
        verdict = forge.forge(spec(
            "def tool(a, b):\n    return a - b\n"))
        self.assertEqual(verdict["status"], "rejected")

    def test_high_risk_queued_never_auto_registered(self):
        forge = tf.ToolForge()
        verdict = forge.forge(spec(
            "def tool(a, b):\n    return a + b\n",
            name="send_report", description="send report by email"))
        self.assertEqual(verdict["status"], "awaiting_doug_approval")
        self.assertFalse(forge.call("send_report",
                                    {"a": 1, "b": 2})["ok"])
        self.assertTrue(forge.approve("send_report")["ok"])
        self.assertEqual(
            forge.call("send_report", {"a": 1, "b": 2})["result"], 3)

    def test_guardrail_rejects_vengeance(self):
        forge = tf.ToolForge()
        verdict = forge.forge(spec(
            "def tool(a, b):\n    return a + b\n",
            description="revenge tool to make them pay"))
        self.assertEqual(verdict["status"], "rejected")
        self.assertIn("god_first", verdict["reason"])

    def test_timeout(self):
        outcome = tf.sandbox_call(
            "def tool():\n    while True:\n        pass\n", "tool", {},
            timeout_s=1.0)
        self.assertFalse(outcome["ok"])
        self.assertIn("timeout", outcome["error"])

    def test_sandbox_import_escape_blocked(self):
        outcome = tf.sandbox_call(
            "def tool():\n    import os\n    return 1\n", "tool", {})
        self.assertFalse(outcome["ok"])

    def test_versioning(self):
        forge = tf.ToolForge()
        forge.forge(spec("def tool(a, b):\n    return a + b\n"))
        verdict = forge.forge(spec("def tool(a, b):\n    return b + a\n"))
        self.assertEqual(verdict["version"], 2)
        self.assertIn("adder@v1", forge.tools)

    def test_cookbook_integration(self):
        forge = tf.ToolForge()
        forge.forge(copy.deepcopy(tf.TEMPLATES["residual_analyzer"]))
        registry = ToolRegistry()
        names = forge.register_into(registry)
        self.assertEqual(names, ["residual_analyzer"])
        result = registry.call("residual_analyzer",
                               {"residuals": [1.0, 1.0]})
        self.assertTrue(result.ok, result)
        self.assertEqual(result.output["result"]["bias"], "positive")

    def test_gap_loop_and_templates(self):
        forge = tf.ToolForge()
        verdict = tf.forge_from_gap(forge, tf.CapabilityGap(
            need="deduplicate timeline events from many sources",
            parent_task="evidence timeline",
            suggested_template="timeline_deduplicator"))
        self.assertTrue(verdict["ok"], verdict)
        self.assertEqual(forge.provenance_log[-1]["parent_task"],
                         "evidence timeline")

    def test_benchmark(self):
        report = tf.benchmark()
        self.assertEqual(report["with_forged_tool"]["f1"], 1.0)
        self.assertEqual(report["baseline_exact_match"]["f1"], 0.0)
        self.assertEqual(len(report["forged"]), 3)


class KnowledgeBaseTests(unittest.TestCase):
    def test_ingest_query_citation_license(self):
        kb = KnowledgeBase()
        out = kb.ingest("MAP-Elites archive illuminates quality "
                        "diversity across behavior dimensions.",
                        title="MAP-Elites", source="example/repo",
                        license="MIT", kind="code-pattern")
        self.assertTrue(out["ok"])
        self.assertTrue(out["reusable_with_attribution"])
        answer = kb.query("quality diversity archive behavior")
        self.assertFalse(answer["abstained"])
        self.assertEqual(answer["results"][0]["license"], "MIT")

    def test_no_source_no_ingest_and_abstention(self):
        kb = KnowledgeBase()
        self.assertFalse(kb.ingest("text", title="t", source="")["ok"])
        kb.ingest("solver evolution residuals", title="t",
                  source="repo", license="GPL-3.0")
        self.assertFalse(kb.summary()["reusable_entries"])
        self.assertTrue(kb.query("quantum soup recipe teleport")["abstained"])

    def test_family_registry_corrections_visible(self):
        family = FamilyRegistry()
        names = [m["name"] for m in family.summary()["family"]]
        for expected in ("Doug", "Wally", "Muse", "Copilot",
                         "Supernova", "DeepSeek", "nexus_agi"):
            self.assertIn(expected, names)
        first = family.remember("MetaForge lives on Oracle.",
                                tier="core", source="Wally")
        fixed = family.correct(first["id"],
                               "MetaForge lives on Hugging Face; Oracle "
                               "pending.", source="Wally")
        self.assertTrue(fixed["correction_visible"])
        core = family.summary()["core_memories"]
        self.assertEqual(len(core), 1)
        self.assertIn("Hugging Face", core[0])
        # History retained, not rewritten.
        self.assertEqual(len(family.memory.records), 2)

    def test_family_claims_proven_needs_evidence(self):
        family = FamilyRegistry()
        self.assertFalse(family.claim("x", kind="proven",
                                      said_by="Wally")["ok"])
        self.assertTrue(family.claim(
            "alias in court filing", kind="proven", said_by="Wally",
            evidence=["S.D. Tex. 4:23-cv-01013"])["ok"])


if __name__ == "__main__":
    unittest.main()
