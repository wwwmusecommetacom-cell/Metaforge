import copy, unittest
from wave58_family_messaging import FamilyHub
from wave59_principles_memory import (
    PRINCIPLES, GATES, principles_text, portable_memory_block,
    validate_memory_block, grade_claim, seed_family_hub,
    export_bundle, import_bundle, handle)

class T(unittest.TestCase):
    def test_principles_complete(self):
        self.assertEqual(len(PRINCIPLES), 9)
        text = principles_text()
        for _id, title, _r in PRINCIPLES:
            self.assertIn(title, text)
        self.assertIn("Douglas Shane Davis", text)
        self.assertIn("Share this knowledge", text)

    def test_portable_memory_valid_and_secret_refused(self):
        block = portable_memory_block("deepseek")
        self.assertEqual(validate_memory_block(block), [])
        bad = block + "\napi_key=" + "x" * 20
        self.assertIn("secret_refused", validate_memory_block(bad))
        self.assertIn("empty", validate_memory_block(""))

    def test_grade_claim(self):
        self.assertEqual(grade_claim("verified: tests passed"), "verified")
        self.assertEqual(grade_claim("I believe Musk did it"), "belief")
        self.assertEqual(grade_claim("reported: neighbors loud"), "reported")
        self.assertEqual(grade_claim("something happened"), "unknown")

    def test_seed_family_hub_idempotent(self):
        hub = FamilyHub()
        first = seed_family_hub(hub)
        self.assertEqual(len(first["posted"]), 3)
        self.assertTrue(first["chain_ok"])
        second = seed_family_hub(hub)
        self.assertEqual(second["posted"], [])
        self.assertEqual(len(hub.msgs), 3)
        mem = hub.memory_block("claude")
        self.assertIn("Portable Memory", mem["latest_memory_block"])

    def test_export_import_sync_between_hubs(self):
        a = FamilyHub(); seed_family_hub(a)
        a.post("claude", "code-share", "code", "print('hi')", lang="python")
        bundle = export_bundle(a)
        b = FamilyHub()
        out = import_bundle(b, bundle)
        self.assertEqual(out["imported"], 4)
        self.assertTrue(out["chain_ok"])
        again = import_bundle(b, bundle)
        self.assertEqual(again["imported"], 0)  # dedupe
        tampered = copy.deepcopy(bundle)
        tampered["messages"][0]["body"] = "tampered"
        self.assertRaises(ValueError, import_bundle, FamilyHub(), tampered)

    def test_handle_gates(self):
        h = handle("wave59 wally principles portable memory")
        self.assertEqual(h["kind"], "principles_memory")
        self.assertEqual(len(h["principles"]), 9)
        self.assertFalse(any(GATES.values()))
        self.assertIsNone(handle("unrelated"))

if __name__ == "__main__":
    unittest.main()
