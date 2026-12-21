import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from tracing import Tracer


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        self.now += 0.01
        return self.now


class TestTracer(unittest.TestCase):
    def test_nested_spans_and_summary(self):
        tracer = Tracer(clock=FakeClock())
        with tracer.span("outer"):
            with tracer.span("inner", task="knapsack"):
                tracer.event("held_out", fitness=0.99)
        summary = tracer.summary()
        self.assertEqual(summary["spans"], 2)
        self.assertEqual(summary["errors"], 0)
        self.assertTrue(summary["chain_valid"])
        inner = [s for s in tracer.spans if s.name == "inner"][0]
        outer = [s for s in tracer.spans if s.name == "outer"][0]
        self.assertEqual(inner.parent_id, outer.span_id)

    def test_error_span_recorded_and_reraised(self):
        tracer = Tracer(clock=FakeClock())
        with self.assertRaises(ValueError):
            with tracer.span("boom"):
                raise ValueError("nope")
        self.assertEqual(tracer.summary()["errors"], 1)
        self.assertIn("ValueError", tracer.spans[0].error)

    def test_mental_privacy_redaction(self):
        tracer = Tracer(clock=FakeClock())
        with tracer.span("call", api_key="sk-secret", private_thought="x",
                         note="y" * 500):
            pass
        attrs = tracer.spans[0].attributes
        self.assertIn("redacted", attrs["api_key"])
        self.assertIn("redacted", attrs["private_thought"])
        self.assertIn("truncated sha256:", attrs["note"])

    def test_tampering_breaks_chain(self):
        tracer = Tracer(clock=FakeClock())
        with tracer.span("outer"):
            with tracer.span("inner"):
                pass
        self.assertTrue(tracer.verify_chain())
        tracer.spans[0].attributes["forged"] = True
        self.assertFalse(tracer.verify_chain())

    def test_render_tree(self):
        tracer = Tracer(clock=FakeClock())
        with tracer.span("outer"):
            with tracer.span("inner"):
                pass
        tree = tracer.render_tree()
        self.assertIn("outer", tree)
        self.assertIn("  [ok ] inner", tree)


if __name__ == "__main__":
    unittest.main()
