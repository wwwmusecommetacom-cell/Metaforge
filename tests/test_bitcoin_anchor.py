import hashlib, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import bitcoin_anchor as ba


class TestBitcoinAnchor(unittest.TestCase):
    def test_merkle_proof_verifies_and_tamper_fails(self):
        hashes = [ba.sha256_hex(f"item{i}".encode()) for i in range(5)]
        root = ba.merkle_root(hashes)
        proof = ba.merkle_proof(hashes, 2)
        self.assertTrue(ba.verify_proof(hashes[2], proof, root))
        fake = ba.sha256_hex(b"tampered")
        self.assertFalse(ba.verify_proof(fake, proof, root))

    def test_op_return_script_format(self):
        root = ba.sha256_hex(b"metaforge")
        script = ba.op_return_script(root)
        self.assertTrue(script.startswith("6a24"))  # OP_RETURN, push 36
        self.assertIn(b"MFGE".hex(), script)
        self.assertTrue(script.endswith(root))

    def test_manifest_is_dry_run_with_conscience_gate(self):
        manifest = ba.anchor_manifest({"a": b"hello"})
        self.assertIn("not broadcast", manifest["protocol"])
        self.assertIn("pause_and_ask", manifest["conscience_gate"])


if __name__ == "__main__":
    unittest.main()
