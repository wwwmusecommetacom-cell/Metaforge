import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import cookbook as cb

SCHEMA = {"type": "object", "required": ["task", "fitness"],
          "properties": {"task": {"type": "string"},
                         "fitness": {"type": "number", "minimum": 0,
                                     "maximum": 1},
                         "generations": {"type": "integer"}},
          "additional_properties": False}


class TestStructuredOutputs(unittest.TestCase):
    def test_valid_object_passes(self):
        result = cb.validate_structured(
            {"task": "knapsack", "fitness": 0.99}, SCHEMA)
        self.assertTrue(result.ok)

    def test_repairs_are_reported_not_silent(self):
        result = cb.parse_structured(
            '```json\n{"task": "grid", "fitness": "0.72", '
            '"generations": "30"}\n```', SCHEMA)
        self.assertTrue(result.ok)
        self.assertEqual(result.value["fitness"], 0.72)
        self.assertEqual(result.value["generations"], 30)
        self.assertEqual(len(result.repairs), 2)

    def test_out_of_range_and_missing_and_extra_fail(self):
        self.assertFalse(cb.validate_structured(
            {"task": "x", "fitness": 1.5}, SCHEMA).ok)
        self.assertFalse(cb.validate_structured(
            {"fitness": 0.5}, SCHEMA).ok)
        self.assertFalse(cb.validate_structured(
            {"task": "x", "fitness": 0.5, "surprise": 1}, SCHEMA).ok)

    def test_bool_is_not_a_number(self):
        self.assertFalse(cb.validate_structured(
            {"task": "x", "fitness": True}, SCHEMA).ok)

    def test_invalid_json_fails_cleanly(self):
        self.assertFalse(cb.parse_structured("not json", SCHEMA).ok)


class TestGuardrails(unittest.TestCase):
    def test_god_first_blocks_vengeance(self):
        verdict = cb.check_guardrails("Take revenge on them")
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.rail, "god_first")

    def test_mental_privacy_blocks_mind_claims(self):
        verdict = cb.check_guardrails("Decode thoughts from the brain")
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.rail, "mental_privacy")

    def test_honest_claims_blocks_overclaims(self):
        self.assertFalse(
            cb.check_guardrails("We achieved superintelligence").allowed)
        self.assertFalse(
            cb.check_guardrails("Guaranteed profit for everyone").allowed)

    def test_secrets_blocked(self):
        self.assertFalse(cb.check_guardrails(
            "token ghp_1234567890abcdefghij").allowed)

    def test_honest_reporting_allowed(self):
        self.assertTrue(cb.check_guardrails(
            "Held-out fitness 0.93 across 5 seeds; human review required"
        ).allowed)
        self.assertTrue(cb.check_guardrails(
            "Forgive them and put God first").allowed)


class TestToolRegistry(unittest.TestCase):
    def setUp(self):
        self.registry = cb.ToolRegistry()
        self.registry.register(cb.Tool(
            "add", "Add two numbers",
            {"type": "object", "required": ["a", "b"],
             "properties": {"a": {"type": "number"},
                            "b": {"type": "number"}},
             "additional_properties": False},
            lambda args: args["a"] + args["b"]))
        self.registry.register(cb.Tool(
            "publish", "Publish publicly",
            {"type": "object", "required": ["where"],
             "properties": {"where": {"type": "string"}}},
            lambda args: {"published": args["where"]}, risk="high"))

    def test_valid_call_executes(self):
        result = self.registry.call("add", {"a": 2, "b": "3"})
        self.assertTrue(result.ok)
        self.assertEqual(result.output, 5.0)

    def test_invalid_arguments_return_structured_error(self):
        result = self.registry.call("add", {"a": 2})
        self.assertFalse(result.ok)
        self.assertIn("missing required", result.error)

    def test_unknown_tool_and_high_risk_gate(self):
        self.assertFalse(self.registry.call("nope", {}).ok)
        blocked = self.registry.call("publish", {"where": "world"})
        self.assertFalse(blocked.ok)
        self.assertIn("approval", blocked.error)
        approved = self.registry.call("publish", {"where": "world"},
                                      approved=True)
        self.assertTrue(approved.ok)

    def test_tool_errors_do_not_crash_loop(self):
        self.registry.register(cb.Tool(
            "boom", "Always fails", {"type": "object"},
            lambda args: 1 / 0))
        result = self.registry.call("boom", {})
        self.assertFalse(result.ok)
        self.assertIn("ZeroDivisionError", result.error)


class TestReactLoop(unittest.TestCase):
    def test_loop_uses_tool_then_answers(self):
        registry = cb.ToolRegistry()
        registry.register(cb.Tool(
            "double", "Double a number",
            {"type": "object", "required": ["n"],
             "properties": {"n": {"type": "number"}}},
            lambda args: args["n"] * 2))

        def brain(goal, history, tools):
            if not history:
                return {"thought": "double it", "action": "double",
                        "arguments": {"n": 21}}
            return {"thought": "done",
                    "final": f"Answer {history[-1]['observation']}"}

        run = cb.react_loop("double 21", brain, registry)
        self.assertTrue(run["ok"])
        self.assertEqual(run["answer"], "Answer 42")

    def test_step_budget_is_hard(self):
        registry = cb.ToolRegistry()
        registry.register(cb.Tool(
            "noop", "Do nothing", {"type": "object"}, lambda args: None))
        run = cb.react_loop(
            "loop forever",
            lambda g, h, t: {"thought": "again", "action": "noop",
                             "arguments": {}},
            registry, max_steps=3)
        self.assertFalse(run["ok"])
        self.assertEqual(run["stopped"], "step_budget_exhausted")
        self.assertEqual(len(run["steps"]), 3)

    def test_guardrailed_goal_refused(self):
        run = cb.react_loop("Take revenge on them",
                            lambda g, h, t: {"final": "ok"},
                            cb.ToolRegistry())
        self.assertFalse(run["ok"])
        self.assertEqual(run["stopped"], "guardrail:god_first")


class TestReflection(unittest.TestCase):
    def test_revision_kept_only_when_better(self):
        result = cb.reflect_and_revise(
            "draft",
            critique=lambda text: [] if "evidence" in text else ["no evidence"],
            revise=lambda text, issues: text + " with evidence",
            score=lambda text: 1.0 if "evidence" in text else 0.0)
        self.assertIn("evidence", result["final"])
        self.assertEqual(result["score"], 1.0)

    def test_worse_revision_rejected(self):
        result = cb.reflect_and_revise(
            "good draft",
            critique=lambda text: ["always complain"],
            revise=lambda text, issues: "worse",
            score=lambda text: 1.0 if text == "good draft" else 0.0,
            rounds=2)
        self.assertEqual(result["final"], "good draft")


if __name__ == "__main__":
    unittest.main()
