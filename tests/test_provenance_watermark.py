"""Provenance watermark tests. Canary values are never asserted by
value in output — counts and hashes only."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from provenance_watermark import (  # noqa: E402
    AUTO_DEPLOY, AUTO_SEND, CanaryForge, Detector, FingerprintRegistry,
    ZeroWidthCodec, benchmark, embed_watermark, provenance_header)

SAMPLE = '"""Sample."""\n\n\ndef add(a, b):\n    return a + b\n\n\n' \
         'def mul(a, b):\n    return a * b\n'


class TestZeroWidth(unittest.TestCase):
    def test_roundtrip(self):
        payload = "Metaforge|Douglas Shane Davis|Wally|family|2026-12-22"
        blob = ZeroWidthCodec.encode_text(payload)
        self.assertEqual(ZeroWidthCodec.decode_text(blob), payload)
        self.assertEqual(ZeroWidthCodec.find_payloads("x" + blob + "y"),
                         [payload])

    def test_invisible_and_strippable(self):
        blob = ZeroWidthCodec.encode_text("hello")
        self.assertTrue(all(not c.isprintable() or c in "\u200b\u200c\u200d"
                            for c in blob))
        self.assertEqual(ZeroWidthCodec.strip("a" + blob + "b"), "ab")


class TestCanary(unittest.TestCase):
    def test_deterministic_unique(self):
        forge = CanaryForge("test-seed")
        tokens = forge.canaries(8)
        self.assertEqual(len(set(tokens)), 8)
        self.assertEqual(tokens, CanaryForge("test-seed").canaries(8))
        self.assertNotEqual(tokens[0], CanaryForge("other").canary(0))

    def test_seed_required(self):
        with self.assertRaises(ValueError):
            CanaryForge("")

    def test_registry_hides_values(self):
        forge = CanaryForge("test-seed")
        registry = FingerprintRegistry()
        registry.register_canaries(forge, 4)
        blob = registry.to_json()
        for token in forge.canaries(4):
            self.assertNotIn(token, blob)


class TestEmbedDetect(unittest.TestCase):
    def setUp(self):
        self.forge = CanaryForge("test-seed")
        self.marked = embed_watermark(SAMPLE, self.forge, count=4)
        self.registry = FingerprintRegistry()
        self.registry.register("sample", self.marked)
        self.registry.register_canaries(self.forge, 4)
        self.detector = Detector(self.registry)

    def test_embed_distributes(self):
        report = self.detector.scan_text("marked", self.marked)
        self.assertEqual(report.canary_hits, 4)
        self.assertEqual(report.known_canary_hits, 4)
        self.assertTrue(any("Metaforge" in p for p in report.payloads))
        self.assertTrue(report.identified)

    def test_stripped_still_identified_by_fingerprint(self):
        stripped = "\n".join(ln.split("#")[0] for ln in
                             self.marked.split("\n"))
        report = self.detector.scan_text("stripped", stripped)
        self.assertEqual(report.canary_hits, 0)
        self.assertGreaterEqual(report.similarity, 0.9)
        self.assertTrue(report.identified)

    def test_unrelated_not_identified(self):
        other = "def totally_different(x):\n    return x ** 3 - 1\n"
        report = self.detector.scan_text("other", other)
        self.assertFalse(report.identified)

    def test_header_carries_payload(self):
        header = provenance_header()
        self.assertIn("Douglas Shane Davis", header)
        payloads = ZeroWidthCodec.find_payloads(header)
        self.assertTrue(any("Wally" in p for p in payloads))

    def test_registry_json_roundtrip(self):
        clone = FingerprintRegistry.from_json(self.registry.to_json())
        name, score = clone.best_match(self.marked)
        self.assertEqual(name, "sample")
        self.assertEqual(score, 1.0)

    def test_scan_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "a.py"), "w") as fh:
                fh.write(self.marked)
            with open(os.path.join(tmp, "b.py"), "w") as fh:
                fh.write("x = 1\n")
            reports = self.detector.scan_dir(tmp)
            self.assertEqual(len(reports), 2)
            self.assertTrue(any(r.identified for r in reports))


class TestBenchmarkAndGates(unittest.TestCase):
    def test_benchmark(self):
        result = benchmark(seeds=10)
        self.assertEqual(result["detector_recall"]["verbatim"], 1.0)
        self.assertEqual(result["detector_recall"]["obfuscated"], 1.0)
        self.assertEqual(
            result["exact_hash_baseline_recall"]["obfuscated"], 0.0)
        # Honest hard case: restructured+padded is a lead, not proof.
        self.assertLess(result["mean_similarity"]["restructured"], 0.9)
        self.assertGreater(result["mean_similarity"]["restructured"], 0.5)

    def test_doug_gates(self):
        self.assertFalse(AUTO_SEND)
        self.assertFalse(AUTO_DEPLOY)


if __name__ == "__main__":
    unittest.main()
